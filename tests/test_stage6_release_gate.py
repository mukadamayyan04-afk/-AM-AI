import json
import tempfile
import unittest
from pathlib import Path

from novara.evaluation.release_gate import (sha256_file, validate_full_test_report,
    validate_training_reports, validate_evaluation_comparison, validate_release_manifest)


class ReleaseGateTests(unittest.TestCase):
    def test_missing_checkpoint_fails_closed(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            manifest = root / "release.json"
            manifest.write_text(json.dumps({"schema_version": 1}), encoding="utf-8")
            with self.assertRaises((ValueError, FileNotFoundError)):
                validate_release_manifest(manifest)


    def test_release_gate_rejects_failed_full_suite_summary(self):
        with self.assertRaisesRegex(ValueError, "contains failing tests"):
            validate_full_test_report({"summary": {
                "total": 120, "passed": 118, "failed": 2, "skipped": 0
            }})

    def test_release_gate_accepts_clean_full_suite_summary(self):
        result = validate_full_test_report({"summary": {
            "total": 120, "passed": 118, "failed": 0, "skipped": 2
        }})
        self.assertEqual(result["passed"], 118)
        self.assertEqual(result["failed"], 0)

    def test_release_gate_rejects_incomplete_test_totals(self):
        with self.assertRaisesRegex(ValueError, "incomplete"):
            validate_full_test_report({"summary": {
                "total": 120, "passed": 117, "failed": 0, "skipped": 2
            }})


    def test_release_gate_requires_exact_training_checkpoint_hashes(self):
        base = {"status": "training_completed", "training": {
            "latest_checkpoint_sha256": "a" * 64,
            "best_checkpoint_sha256": "b" * 64,
        }}
        sft = {"status": "sft_training_completed",
               "checkpoint_sha256": "c" * 64,
               "base_checkpoint_sha256": "b" * 64}
        validate_training_reports(base, sft, "b" * 64, "c" * 64)
        sft["base_checkpoint_sha256"] = "a" * 64
        with self.assertRaisesRegex(ValueError, "exact released base checkpoint"):
            validate_training_reports(base, sft, "b" * 64, "c" * 64)
        sft["base_checkpoint_sha256"] = "b" * 64
        with self.assertRaisesRegex(ValueError, "exact release checkpoint"):
            validate_training_reports(base, sft, "d" * 64, "c" * 64)


    def test_release_gate_requires_matching_evaluation_comparison(self):
        baseline = {"benchmark_sha256": "a" * 64, "total": 2,
                    "case_ids": ["1", "2"], "pass_rate": 0.5}
        candidate = {"benchmark_sha256": "a" * 64, "total": 2,
                     "case_ids": ["1", "2"], "pass_rate": 0.75}
        comparison = {"benchmark_sha256": "a" * 64, "case_count": 2,
                      "baseline_pass_rate": 0.5, "candidate_pass_rate": 0.75}
        validate_evaluation_comparison(comparison, baseline, candidate)
        comparison["candidate_pass_rate"] = 1.0
        with self.assertRaisesRegex(ValueError, "candidate_pass_rate"):
            validate_evaluation_comparison(comparison, baseline, candidate)

    def test_release_gate_rejects_inconsistent_evaluation_case_count(self):
        baseline = {"benchmark_sha256": "a" * 64, "total": 3,
                    "case_ids": ["1", "2"], "pass_rate": 0.5}
        candidate = {"benchmark_sha256": "a" * 64, "total": 3,
                     "case_ids": ["1", "2"], "pass_rate": 0.75}
        comparison = {"benchmark_sha256": "a" * 64, "case_count": 3,
                      "baseline_pass_rate": 0.5, "candidate_pass_rate": 0.75}
        with self.assertRaisesRegex(ValueError, "case counts are inconsistent"):
            validate_evaluation_comparison(comparison, baseline, candidate)

    def test_artifact_hash_helper(self):
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "artifact.bin"
            path.write_bytes(b"novara")
            self.assertEqual(len(sha256_file(path)), 64)


if __name__ == "__main__":
    unittest.main()
