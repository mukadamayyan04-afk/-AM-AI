"""Read-only, fail-closed snapshot of AM NOVARA model-readiness gates.

This report never approves data, authenticates reviewers, provisions GPUs, or
claims training. It summarizes evidence files that already exist.
"""
from __future__ import annotations

import argparse
import json
from pathlib import Path

from .data.review_signoff import validate_review_register


def _load(path: str | Path | None):
    if path is None:
        return None
    candidate = Path(path)
    if not candidate.is_file():
        return None
    return json.loads(candidate.read_text(encoding="utf-8"))


def _exists(path: str | Path | None) -> bool:
    return bool(path) and Path(path).is_file()


def build_readiness_report(
    *,
    review_register: str | Path = "docs/reports/indiccorp_near_duplicate_review_register.json",
    pretraining_rights: str | Path = "data/rights_approvals.json",
    sft_rights: str | Path = "data/sft_rights_approvals.json",
    production_manifest: str | Path | None = None,
    gpu_preflight_report: str | Path | None = None,
    base_checkpoint: str | Path | None = None,
    sft_manifest: str | Path | None = None,
    sft_admission_report: str | Path | None = None,
    sft_checkpoint: str | Path | None = None,
    baseline_evaluation: str | Path | None = None,
    sft_evaluation: str | Path | None = None,
    release_manifest: str | Path | None = None,
    expected_review_total: int = 314,
) -> dict:
    review_doc = _load(review_register)
    review = {"valid": False, "total": expected_review_total, "reviewed": 0}
    if review_doc is not None:
        try:
            result = validate_review_register(review_register, expected_review_total)
            review.update(result)
        except (ValueError, TypeError, KeyError) as exc:
            decisions = review_doc.get("decisions", [])
            if not isinstance(decisions, list):
                decisions = []
            reviewed = sum(
                1 for item in decisions
                if isinstance(item, dict) and item.get("status") == "reviewed"
            )
            review.update({
                "reviewed": min(reviewed, expected_review_total),
                "unresolved_candidate_ids": list(range(reviewed + 1, expected_review_total + 1)),
                "invalid_attestation_candidate_ids": [],
                "validation_error": str(exc),
            })

    pre_rights_doc = _load(pretraining_rights) or {}
    sft_rights_doc = _load(sft_rights) or {}
    pre_approvals = pre_rights_doc.get("approvals", [])
    sft_approvals = sft_rights_doc.get("approvals", [])
    if not isinstance(pre_approvals, list) or not isinstance(sft_approvals, list):
        raise ValueError("Rights approval registers must contain approvals arrays")

    production_doc = _load(production_manifest)
    production_approved = bool(
        isinstance(production_doc, dict)
        and production_doc.get("corpus_classification") == "production"
        and production_doc.get("finalization_status") == "approved"
        and isinstance(production_doc.get("finalization_evidence"), dict)
    )

    gpu_doc = _load(gpu_preflight_report)
    gpu_runtime = gpu_doc.get("runtime", {}) if isinstance(gpu_doc, dict) else {}
    gpu_verified = bool(
        isinstance(gpu_doc, dict)
        and gpu_doc.get("ready_for_gpu_training") is True
        and isinstance(gpu_runtime, dict)
        and gpu_runtime.get("cuda_available") is True
        and isinstance(gpu_runtime.get("devices"), list)
        and len(gpu_runtime["devices"]) > 0
    )

    sft_admission_doc = _load(sft_admission_report)
    sft_admitted = bool(
        isinstance(sft_admission_doc, dict) and sft_admission_doc.get("admitted") is True
    )

    artifacts = {
        "base_checkpoint": _exists(base_checkpoint),
        "sft_manifest": _exists(sft_manifest),
        "sft_admission_report": _exists(sft_admission_report),
        "sft_checkpoint": _exists(sft_checkpoint),
        "baseline_evaluation": _exists(baseline_evaluation),
        "sft_evaluation": _exists(sft_evaluation),
        "release_manifest": _exists(release_manifest),
    }

    base_ready = bool(
        review.get("valid")
        and len(pre_approvals) > 0
        and production_approved
        and gpu_verified
    )
    sft_ready = bool(
        artifacts["base_checkpoint"]
        and sft_admitted
        and artifacts["sft_manifest"]
    )
    release_validation = None
    release_validation_error = None
    if _exists(release_manifest):
        try:
            from .evaluation.release_gate import validate_release_manifest
            release_validation = validate_release_manifest(release_manifest)
        except Exception as exc:
            release_validation_error = str(exc)
    release_validated = bool(
        isinstance(release_validation, dict) and release_validation.get("valid") is True
    )
    release_ready = bool(
        base_ready and sft_ready and release_validated
        and artifacts["sft_checkpoint"]
        and artifacts["baseline_evaluation"]
        and artifacts["sft_evaluation"]
    )

    return {
        "schema_version": 1,
        "project": "AM NOVARA",
        "overall_status": "ready_for_release" if release_ready else "not_ready",
        "human_duplicate_review": {
            "reviewed": review.get("reviewed", 0),
            "required": expected_review_total,
            "structurally_valid": review.get("valid", False),
            "unresolved_count": len(review.get("unresolved_candidate_ids", [])),
            "invalid_attestation_count": len(review.get("invalid_attestation_candidate_ids", [])),
        },
        "rights_registers": {
            "pretraining_approval_records_present": len(pre_approvals),
            "sft_approval_records_present": len(sft_approvals),
            "note": "Record counts are not legal clearance; exact-source admission validators remain authoritative.",
        },
        "production_corpus": {"manifest_present": production_doc is not None, "approved": production_approved},
        "gpu_environment": {"report_present": gpu_doc is not None, "verified_cuda_device": gpu_verified},
        "artifacts_present": artifacts,
        "gates": {
            "ready_to_start_base_training": base_ready,
            "ready_to_start_sft": sft_ready,
            "ready_for_release": release_ready,
            "release_manifest_validated": release_validated,
            "release_validation_error": release_validation_error,
        },
        "limitations": [
            "This is a read-only status summary, not a substitute for corpus, rights, training, or release validators.",
            "It cannot authenticate reviewer identity, qualifications, evidence URLs, or publisher permissions.",
            "A file's presence does not prove model quality; release validation must verify hashes and report identities.",
        ],
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--review-register", default="docs/reports/indiccorp_near_duplicate_review_register.json")
    parser.add_argument("--pretraining-rights", default="data/rights_approvals.json")
    parser.add_argument("--sft-rights", default="data/sft_rights_approvals.json")
    parser.add_argument("--production-manifest")
    parser.add_argument("--gpu-preflight-report")
    parser.add_argument("--base-checkpoint")
    parser.add_argument("--sft-manifest")
    parser.add_argument("--sft-admission-report")
    parser.add_argument("--sft-checkpoint")
    parser.add_argument("--baseline-evaluation")
    parser.add_argument("--sft-evaluation")
    parser.add_argument("--release-manifest")
    parser.add_argument("--expected-review-total", type=int, default=314)
    parser.add_argument("--output")
    args = parser.parse_args()
    report = build_readiness_report(
        review_register=args.review_register,
        pretraining_rights=args.pretraining_rights,
        sft_rights=args.sft_rights,
        production_manifest=args.production_manifest,
        gpu_preflight_report=args.gpu_preflight_report,
        base_checkpoint=args.base_checkpoint,
        sft_manifest=args.sft_manifest,
        sft_admission_report=args.sft_admission_report,
        sft_checkpoint=args.sft_checkpoint,
        baseline_evaluation=args.baseline_evaluation,
        sft_evaluation=args.sft_evaluation,
        release_manifest=args.release_manifest,
        expected_review_total=args.expected_review_total,
    )
    rendered = json.dumps(report, indent=2, ensure_ascii=False)
    print(rendered)
    if args.output:
        destination = Path(args.output)
        destination.parent.mkdir(parents=True, exist_ok=True)
        destination.write_text(rendered + "\\n", encoding="utf-8")


if __name__ == "__main__":
    main()
