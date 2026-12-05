"""Freeze a production corpus only after human, rights and data-integrity gates pass."""
from __future__ import annotations

import argparse
import hashlib
import json
import os
import tempfile
from pathlib import Path

from .audit import audit_splits
from .pretraining_rights import validate_pretraining_rights
from .review_signoff import validate_review_register


def _sha256(path: str | Path) -> str:
    digest = hashlib.sha256()
    with Path(path).open("rb") as stream:
        for chunk in iter(lambda: stream.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def finalize_corpus(train_jsonl, validation_jsonl, dataset_manifest,
                    review_register, rights_approvals, output_manifest,
                    expected_review_total=314):
    train_path, validation_path = Path(train_jsonl), Path(validation_jsonl)
    source_manifest_path = Path(dataset_manifest)
    manifest = json.loads(source_manifest_path.read_text(encoding="utf-8"))
    if manifest.get("schema_version") != 3:
        raise ValueError("Expected prepared dataset manifest schema_version=3")
    if not train_path.is_file() or not validation_path.is_file():
        raise FileNotFoundError("Both train and validation JSONL files are required")
    for split, path in (("train", train_path), ("validation", validation_path)):
        expected = manifest.get("outputs", {}).get(split, {}).get("sha256")
        if not expected or _sha256(path) != expected:
            raise ValueError(f"{split} split hash does not match source manifest")
        expected_count = manifest.get("counts", {}).get(f"{split}_records")
        if type(expected_count) is not int or expected_count < 1:
            raise ValueError(f"{split} split must contain at least one manifest-counted record")

    review = validate_review_register(
        review_register,
        expected_review_total,
        expected_dataset_revisions=manifest.get("dataset_revisions"),
        expected_train_sha256=manifest.get("outputs", {}).get("train", {}).get("sha256"),
        expected_validation_sha256=manifest.get("outputs", {}).get("validation", {}).get("sha256"),
    )
    if not review["valid"]:
        raise ValueError(
            f"Human duplicate review incomplete: {len(review['unresolved_candidate_ids'])} unresolved, "
            f"{len(review['invalid_attestation_candidate_ids'])} invalid attestations"
        )
    rights = validate_pretraining_rights(source_manifest_path, rights_approvals)
    audit = audit_splits(train_path, validation_path, near_duplicate_sample_limit=0)
    if not audit.get("passed"):
        raise ValueError("Full-split dataset integrity audit failed")
    for split in ("train", "validation"):
        if audit.get("counts", {}).get(f"{split}_records", 0) < 1:
            raise ValueError(f"Full-split audit found an empty {split} split")
        if audit["counts"].get(f"{split}_records") != manifest["counts"][f"{split}_records"]:
            raise ValueError(f"Full-split audit {split} record count does not match manifest")
    if audit.get("cross_split_exact_duplicate_count", 0):
        raise ValueError("Cross-split exact duplicates remain")
    if audit.get("cross_split_group_leakage_count", 0):
        raise ValueError("Cross-split group leakage remains")
    if audit.get("missing_provenance_records", 0):
        raise ValueError("Records with missing provenance remain")
    if audit.get("near_duplicate_candidate_count_capped", 0):
        raise ValueError("Near-duplicate candidates remain unresolved")

    finalized = dict(manifest)
    finalized["corpus_classification"] = "production"
    finalized["finalization_status"] = "approved"
    finalized["finalization_evidence"] = {
        "train_sha256": _sha256(train_path),
        "validation_sha256": _sha256(validation_path),
        "review_register_sha256": _sha256(review_register),
        "reviewed_candidates": review["reviewed"],
        "rights_approvals_sha256": rights["approvals_sha256"],
        "rights_source_id": rights["source_id"],
        "rights_source_revisions": rights["source_revisions"],
        "full_split_audit": {
            "passed": audit["passed"],
            "train_records": audit["counts"]["train_records"],
            "validation_records": audit["counts"]["validation_records"],
            "cross_split_exact_duplicate_count": audit["cross_split_exact_duplicate_count"],
            "cross_split_group_leakage_count": audit["cross_split_group_leakage_count"],
            "missing_provenance_records": audit["missing_provenance_records"],
            "near_duplicate_candidate_count": audit["near_duplicate_candidate_count_capped"],
        },
    }
    destination = Path(output_manifest)
    destination.parent.mkdir(parents=True, exist_ok=True)
    fd, temporary = tempfile.mkstemp(prefix=destination.name + ".", suffix=".tmp", dir=destination.parent)
    try:
        with os.fdopen(fd, "w", encoding="utf-8") as stream:
            json.dump(finalized, stream, indent=2, ensure_ascii=False, allow_nan=False)
            stream.write("\n")
            stream.flush()
            os.fsync(stream.fileno())
        os.replace(temporary, destination)
    except Exception:
        try:
            os.unlink(temporary)
        except FileNotFoundError:
            pass
        raise
    return {
        "status": "finalized",
        "corpus_classification": "production",
        "manifest": str(destination),
        "manifest_sha256": _sha256(destination),
        "reviewed_candidates": review["reviewed"],
        "rights_source_id": rights["source_id"],
        "rights_source_revisions": rights["source_revisions"],
        "train_sha256": _sha256(train_path),
        "validation_sha256": _sha256(validation_path),
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--train-jsonl", required=True)
    parser.add_argument("--validation-jsonl", required=True)
    parser.add_argument("--dataset-manifest", required=True)
    parser.add_argument("--review-register", default="docs/reports/indiccorp_near_duplicate_review_register.json")
    parser.add_argument("--rights-approvals", default="data/rights_approvals.json")
    parser.add_argument("--output-manifest", required=True)
    parser.add_argument("--expected-review-total", type=int, default=314)
    args = parser.parse_args()
    result = finalize_corpus(
        args.train_jsonl, args.validation_jsonl, args.dataset_manifest,
        args.review_register, args.rights_approvals, args.output_manifest,
        args.expected_review_total,
    )
    print(json.dumps(result, indent=2, ensure_ascii=False))


if __name__ == "__main__":
    main()
