"""Fail-closed validation of a NOVARA release evidence manifest."""
from __future__ import annotations

import argparse
import hashlib
import json
from pathlib import Path

from .tasks import _validate_report


def sha256_file(path: str | Path) -> str:
    digest = hashlib.sha256()
    with Path(path).open("rb") as stream:
        for chunk in iter(lambda: stream.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def _artifact(root: Path, entry: dict, label: str) -> str:
    if not isinstance(entry, dict) or not isinstance(entry.get("path"), str) or not isinstance(entry.get("sha256"), str):
        raise ValueError(f"{label} must contain path and sha256")
    path = (root / entry["path"]).resolve()
    if root.resolve() not in path.parents and path != root.resolve():
        raise ValueError(f"{label} path escapes release-manifest directory")
    if not path.is_file():
        raise FileNotFoundError(f"{label} artifact missing: {path}")
    actual = sha256_file(path)
    if actual != entry["sha256"]:
        raise ValueError(f"{label} SHA-256 mismatch")
    return actual


def _json_report(root: Path, relative: str, label: str) -> dict:
    if not isinstance(relative, str) or not relative:
        raise ValueError(f"{label} path is required")
    path = (root / relative).resolve()
    if root.resolve() not in path.parents and path != root.resolve():
        raise ValueError(f"{label} path escapes release-manifest directory")
    report = json.loads(path.read_text(encoding="utf-8"))
    if not isinstance(report, dict):
        raise ValueError(f"{label} must be a JSON object")
    return report


def validate_full_test_report(test_report: dict) -> dict:
    summary = test_report.get("summary") if isinstance(test_report, dict) else None
    if not isinstance(summary, dict):
        raise ValueError("Full test report must contain a machine-readable summary")
    total = summary.get("total")
    passed = summary.get("passed")
    failed = summary.get("failed")
    skipped = summary.get("skipped", 0)
    if (type(total) is not int or type(passed) is not int or type(failed) is not int
            or type(skipped) is not int or total < 1 or passed < 0 or failed < 0
            or skipped < 0 or passed + failed + skipped != total or failed != 0):
        raise ValueError("Full test report is incomplete or contains failing tests")
    return {"total": total, "passed": passed, "failed": failed, "skipped": skipped}


def validate_evaluation_comparison(comparison: dict, baseline: dict, candidate: dict) -> None:
    if not isinstance(comparison, dict):
        raise ValueError("Evaluation comparison report is required")
    expected = {
        "benchmark_sha256": baseline.get("benchmark_sha256"),
        "case_count": baseline.get("total"),
        "baseline_pass_rate": baseline.get("pass_rate"),
        "candidate_pass_rate": candidate.get("pass_rate"),
    }
    for key, value in expected.items():
        if comparison.get(key) != value:
            raise ValueError(f"Evaluation comparison report does not match {key}")
    if baseline.get("benchmark_sha256") != candidate.get("benchmark_sha256"):
        raise ValueError("Baseline and SFT evaluation benchmark hashes differ")
    baseline_ids = baseline.get("case_ids")
    candidate_ids = candidate.get("case_ids")
    if (not isinstance(baseline_ids, list) or not isinstance(candidate_ids, list)
            or len(baseline_ids) != baseline.get("total")
            or len(candidate_ids) != candidate.get("total")
            or baseline.get("total") != candidate.get("total")):
        raise ValueError("Baseline and SFT evaluation case counts are inconsistent")
    if baseline_ids != candidate_ids:
        raise ValueError("Baseline and SFT evaluation case identities/order differ")


def validate_training_reports(base_training: dict, sft_training: dict,
                             base_checkpoint_sha256: str, sft_checkpoint_sha256: str) -> None:
    if base_training.get("status") != "training_completed":
        raise ValueError("Base training run report does not confirm completed training")
    base_run = base_training.get("training")
    if not isinstance(base_run, dict) or base_checkpoint_sha256 not in {
        base_run.get("latest_checkpoint_sha256"), base_run.get("best_checkpoint_sha256")
    }:
        raise ValueError("Base run report does not hash the exact release checkpoint")
    if sft_training.get("status") != "sft_training_completed":
        raise ValueError("SFT training run report does not confirm completed SFT")
    if sft_training.get("checkpoint_sha256") != sft_checkpoint_sha256:
        raise ValueError("SFT run report does not hash the exact release checkpoint")
    if sft_training.get("base_checkpoint_sha256") != base_checkpoint_sha256:
        raise ValueError("SFT run report does not identify the exact released base checkpoint")


def validate_release_manifest(manifest_path: str | Path) -> dict:
    manifest_path = Path(manifest_path).resolve()
    root = manifest_path.parent
    doc = json.loads(manifest_path.read_text(encoding="utf-8"))
    if doc.get("schema_version") != 1:
        raise ValueError("Unsupported release manifest schema")
    base_sha = _artifact(root, doc.get("base_checkpoint"), "base_checkpoint")
    sft_sha = _artifact(root, doc.get("sft_checkpoint"), "sft_checkpoint")
    _artifact(root, doc.get("tokenizer"), "tokenizer")
    base_eval = _json_report(root, doc.get("baseline_evaluation"), "baseline_evaluation")
    sft_eval = _json_report(root, doc.get("sft_evaluation"), "sft_evaluation")
    for label, report, expected in (("baseline", base_eval, base_sha), ("SFT", sft_eval, sft_sha)):
        _validate_report(report, label)
        model_run = report.get("model_run")
        if not isinstance(model_run, dict) or model_run.get("checkpoint_sha256") != expected:
            raise ValueError(f"{label} evaluation does not identify the exact release checkpoint")
    comparison = _json_report(root, doc.get("evaluation_comparison"), "evaluation_comparison")
    validate_evaluation_comparison(comparison, base_eval, sft_eval)
    tests = doc.get("full_test_suite")
    if not isinstance(tests, dict) or tests.get("passed") is not True:
        raise ValueError("Full test suite must be explicitly marked passed")
    test_report = _json_report(root, tests.get("report"), "full_test_suite report")
    test_summary = validate_full_test_report(test_report)
    gates = doc.get("data_gates")
    required_gates = ("duplicate_review_passed", "pretraining_rights_passed", "sft_rights_passed")
    if not isinstance(gates, dict) or any(gates.get(key) is not True for key in required_gates):
        raise ValueError("All duplicate-review and rights gates must explicitly pass")
    _json_report(root, gates.get("pretraining_manifest"), "pretraining manifest")
    _json_report(root, gates.get("sft_manifest"), "SFT manifest")
    reports = doc.get("training_run_reports")
    if not isinstance(reports, dict):
        raise ValueError("Training run reports are required")
    base_training = _json_report(root, reports.get("base"), "base training run report")
    sft_training = _json_report(root, reports.get("sft"), "SFT training run report")
    validate_training_reports(base_training, sft_training, base_sha, sft_sha)
    return {
        "valid": True,
        "base_checkpoint_sha256": base_sha,
        "sft_checkpoint_sha256": sft_sha,
        "benchmark_sha256": base_eval["benchmark_sha256"],
        "test_suite_passed": True,
        "data_gates_passed": True,
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("manifest")
    args = parser.parse_args()
    result = validate_release_manifest(args.manifest)
    print(json.dumps(result, indent=2))


if __name__ == "__main__":
    main()
