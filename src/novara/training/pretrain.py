# src/novara/training/pretrain.py

"""Fail-closed pretraining launcher for AM NOVARA.

Validates source manifests, train/validation integrity, tokenizer identity and
hardware before encoding or starting a real training run.
"""
from __future__ import annotations

import argparse
import hashlib
import json
from pathlib import Path

from ..config import NovaraConfig
from ..data.audit import audit_splits
from ..data.pretraining_rights import validate_pretraining_rights
from ..tokenizer import NovaraTokenizer, validate_tokenizer_config


def sha256_file(path: str | Path) -> str:
    digest = hashlib.sha256()
    with Path(path).open("rb") as handle:
        for block in iter(lambda: handle.read(1024 * 1024), b""):
            digest.update(block)
    return digest.hexdigest()


def validate_dataset_manifest(manifest_path, train_path, validation_path) -> dict:
    manifest_path = Path(manifest_path)
    manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
    if manifest.get("schema_version") != 3:
        raise ValueError("Expected dataset manifest schema_version=3")
    for split, supplied_path in (("train", train_path), ("validation", validation_path)):
        entry = manifest.get("outputs", {}).get(split, {})
        expected_hash = entry.get("sha256")
        path = Path(supplied_path)
        if not path.is_file():
            raise FileNotFoundError(path)
        if not expected_hash or sha256_file(path) != expected_hash:
            raise ValueError(f"{split} JSONL SHA-256 does not match dataset manifest")
        expected_count = manifest.get("counts", {}).get(f"{split}_records")
        if not isinstance(expected_count, int) or expected_count <= 0:
            raise ValueError(f"Dataset manifest has no positive {split}_records count")
    return {
        "manifest": str(manifest_path),
        "source_id": manifest.get("source_id"),
        "source_revision": (manifest.get("dataset_revisions") or [None])[0],
        "license_declaration": manifest.get("license"),
        "train_sha256": sha256_file(train_path),
        "validation_sha256": sha256_file(validation_path),
        "counts": manifest["counts"],
    }


def validate_corpus_classification(manifest_payload: dict, allow_pilot_corpus: bool = False) -> str:
    """Require an explicitly finalized production corpus or an explicit pilot override."""
    classification = manifest_payload.get("corpus_classification")
    if classification == "production":
        if manifest_payload.get("finalization_status") != "approved":
            raise ValueError("Production corpus manifest lacks approved finalization evidence")
        return "production"
    if classification == "pilot":
        if not allow_pilot_corpus:
            raise ValueError("Pilot corpus blocked for base pretraining; use --allow-pilot-corpus only for a labelled pilot run")
        return "pilot"
    raise ValueError("Dataset manifest must be finalized as corpus_classification=production or explicitly classified pilot")


def validate_pretraining_inputs(config_path, tokenizer_path, train_jsonl,
                                validation_jsonl, dataset_manifest,
                                output_dir, require_cuda=True,
                                allow_pilot_corpus=False,
                                rights_approvals_path="data/rights_approvals.json") -> dict:
    config = NovaraConfig.from_json(config_path)
    tokenizer = NovaraTokenizer(tokenizer_path)
    tokenizer_identity = validate_tokenizer_config(tokenizer, config)
    dataset = validate_dataset_manifest(dataset_manifest, train_jsonl, validation_jsonl)
    rights = validate_pretraining_rights(dataset_manifest, rights_approvals_path)
    # Pretraining admission requires an all-record near-duplicate scan, not the bounded 10k default.
    audit = audit_splits(train_jsonl, validation_jsonl, near_duplicate_sample_limit=0)
    if audit["counts"].get("train_records", 0) != dataset["counts"]["train_records"]:
        raise ValueError("Actual train record count does not match dataset manifest")
    if audit["counts"].get("validation_records", 0) != dataset["counts"]["validation_records"]:
        raise ValueError("Actual validation record count does not match dataset manifest")
    if not audit["passed"]:
        raise ValueError("Dataset split audit failed: exact duplicates, leakage, invalid rows or missing provenance")
    if audit["cross_split_exact_duplicate_count"] or audit["cross_split_group_leakage_count"]:
        raise ValueError("Train/validation exact or group leakage detected")
    if audit["near_duplicate_sample_limit"] != 0:
        raise ValueError("Pretraining requires a full-corpus near-duplicate scan")
    if audit["near_duplicate_candidate_count_capped"]:
        raise ValueError(
            "Near-duplicate candidates require manual review before pretraining: "
            f"{audit['near_duplicate_candidate_count_capped']} candidate pairs surfaced"
        )
    manifest_payload = json.loads(Path(dataset_manifest).read_text(encoding="utf-8"))
    corpus_classification = validate_corpus_classification(manifest_payload, allow_pilot_corpus)
    from .preflight import inspect_training_environment
    hardware = inspect_training_environment(config)
    if require_cuda and not hardware["runtime"]["cuda_available"]:
        raise RuntimeError("CUDA is required for the 42M foundation-model run; refusing CPU fallback.")
    return {
        "status": "validated",
        "model": config.to_dict(),
        "parameter_count": hardware["parameter_count"],
        "tokenizer": tokenizer_identity,
        "dataset": dataset,
        "rights_admission": rights,
        "split_audit": {
            "passed": audit["passed"],
            "cross_split_exact_duplicate_count": audit["cross_split_exact_duplicate_count"],
            "cross_split_group_leakage_count": audit["cross_split_group_leakage_count"],
            "missing_provenance_records": audit["missing_provenance_records"],
            "near_duplicate_records_scanned": audit["near_duplicate_records_sampled"],
            "near_duplicate_candidate_count": audit["near_duplicate_candidate_count_capped"],
            "near_duplicate_scan_limit": audit["near_duplicate_sample_limit"],
        },
        "hardware": hardware["runtime"],
        "require_cuda": require_cuda,
        "pilot_corpus_override": allow_pilot_corpus,
        "output_dir": str(output_dir),
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--config", default="configs/novara-base-42m.json")
    parser.add_argument("--train-jsonl", required=True)
    parser.add_argument("--validation-jsonl", required=True)
    parser.add_argument("--dataset-manifest", required=True)
    parser.add_argument("--rights-approvals", default="data/rights_approvals.json")
    parser.add_argument("--tokenizer", default="tokenizers/novara_native_32k.json")
    parser.add_argument("--output-dir", default="runs/novara-base-42m")
    parser.add_argument("--max-steps", type=int, default=10000)
    parser.add_argument("--batch-size", type=int, default=1)
    parser.add_argument("--grad-accum", type=int, default=16)
    parser.add_argument("--learning-rate", type=float, default=3e-4)
    parser.add_argument("--warmup-steps", type=int, default=500)
    parser.add_argument("--eval-interval", type=int, default=250)
    parser.add_argument("--eval-batches", type=int, default=20)
    parser.add_argument("--save-interval", type=int, default=250)
    parser.add_argument("--resume")
    parser.add_argument("--allow-pilot-corpus", action="store_true")
    parser.add_argument("--allow-cpu-smoke", action="store_true",
                        help="Permit CPU only for explicitly reduced smoke configs, never the 42M config.")
    parser.add_argument("--validate-only", action="store_true",
                        help="Run all gates and print a report without encoding or training.")
    args = parser.parse_args()

    report = validate_pretraining_inputs(
        args.config, args.tokenizer, args.train_jsonl, args.validation_jsonl,
        args.dataset_manifest, args.output_dir,
        require_cuda=not args.allow_cpu_smoke,
        allow_pilot_corpus=args.allow_pilot_corpus,
        rights_approvals_path=args.rights_approvals,
    )
    config = NovaraConfig.from_json(args.config)
    if args.allow_cpu_smoke and report["parameter_count"] >= 10_000_000:
        raise RuntimeError("--allow-cpu-smoke is limited to reduced configs below 10M parameters.")
    print(json.dumps(report, indent=2, ensure_ascii=False), flush=True)
    if args.validate_only:
        return

    out = Path(args.output_dir)
    out.mkdir(parents=True, exist_ok=True)
    train_bin = out / "train.uint32"
    val_bin = out / "validation.uint32"
    from .data import encode_jsonl
    train_manifest = encode_jsonl(args.train_jsonl, args.tokenizer, str(train_bin))
    val_manifest = encode_jsonl(args.validation_jsonl, args.tokenizer, str(val_bin))
    if train_manifest["tokenizer_identity"] != report["tokenizer"] or val_manifest["tokenizer_identity"] != report["tokenizer"]:
        raise RuntimeError("Encoded stream tokenizer identity changed during preparation")

    from .engine import train
    result = train(
        config, str(train_bin), str(val_bin), args.tokenizer, str(out / "checkpoints"),
        max_steps=args.max_steps, batch_size=args.batch_size, grad_accum=args.grad_accum,
        learning_rate=args.learning_rate, warmup_steps=args.warmup_steps,
        eval_interval=args.eval_interval, eval_batches=args.eval_batches,
        save_interval=args.save_interval, resume=args.resume,
        require_cuda=not args.allow_cpu_smoke,
    )
    checkpoint_dir = Path(result["checkpoint_dir"])
    latest_checkpoint = checkpoint_dir / "latest.pt"
    best_checkpoint = checkpoint_dir / "best.pt"
    if not latest_checkpoint.is_file() or not best_checkpoint.is_file():
        raise RuntimeError("Training ended without both latest.pt and best.pt checkpoints")
    result["latest_checkpoint"] = str(latest_checkpoint)
    result["latest_checkpoint_sha256"] = sha256_file(latest_checkpoint)
    result["best_checkpoint"] = str(best_checkpoint)
    result["best_checkpoint_sha256"] = sha256_file(best_checkpoint)
    final = {
        "status": "training_completed",
        "preflight": report,
        "train_stream": train_manifest,
        "validation_stream": val_manifest,
        "training": result,
    }
    (out / "run_summary.json").write_text(json.dumps(final, indent=2), encoding="utf-8")
    print(json.dumps(final, indent=2), flush=True)


if __name__ == "__main__":
    main()