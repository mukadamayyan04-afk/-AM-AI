# tests/test_stage3_dataset_finalization.py

"""Evidence consistency tests for AM NOVARA Mega Stage 3 dataset finalization."""
import json
import unittest
from pathlib import Path


class Stage3DatasetFinalizationTests(unittest.TestCase):
    def test_indiccorp_duplicate_decision_matches_reviewed_audit(self):
        review = json.loads(Path("docs/reports/indiccorp_near_duplicate_manual_review.json").read_text(encoding="utf-8"))
        original = json.loads(Path("docs/reports/indiccorp_v2_sample_4m_x5_quality_audit.json").read_text(encoding="utf-8"))
        reviewed = json.loads(Path("docs/reports/indiccorp_v2_sample_4m_x5_reviewed_quality_audit.json").read_text(encoding="utf-8"))
        reproduced = json.loads(Path("docs/reports/indiccorp_v2_sample_4m_x5_reviewed_quality_audit_reproduced.json").read_text(encoding="utf-8"))

        self.assertEqual(review["reviewed_candidate_count"], 1)
        self.assertEqual(len(review["decisions"]), 1)
        decision = review["decisions"][0]
        self.assertEqual(decision["decision"], "duplicate_variant")
        self.assertNotEqual(decision["keep_sha256"], decision["drop_sha256"])
        self.assertEqual(original["counts"]["train_records"] - reviewed["counts"]["train_records"], 1)
        self.assertEqual(reviewed["counts"]["validation_records"], original["counts"]["validation_records"])
        self.assertEqual(reviewed["near_duplicate_candidate_count_capped"], 0)
        self.assertEqual(reviewed["cross_split_exact_duplicate_count"], 0)
        self.assertEqual(reviewed["cross_split_group_leakage_count"], 0)
        self.assertTrue(reviewed["passed"])
        self.assertEqual(reproduced["files"]["train"]["sha256"], reviewed["files"]["train"]["sha256"])
        self.assertEqual(reproduced["files"]["validation"]["sha256"], reviewed["files"]["validation"]["sha256"])
        self.assertTrue(reproduced["passed"])

    def test_rights_approval_register_fails_closed(self):
        approvals = json.loads(Path("data/rights_approvals.json").read_text(encoding="utf-8"))
        self.assertEqual(approvals["schema_version"], 1)
        self.assertIn("exact source_id + immutable source_revision", approvals["policy"])
        self.assertEqual(approvals["approvals"], [])

    def test_eval_only_sets_are_not_training_sources(self):
        sources = json.loads(Path("data/sources.json").read_text(encoding="utf-8"))
        exclusions = set(sources["rights_audit"]["evaluation_exclusion"])
        self.assertIn("ai4bharat-bpcc:IN22-Gen", exclusions)
        self.assertIn("ai4bharat-bpcc:IN22-Conv", exclusions)
        hinge = {item["id"]: item for item in sources["sources"]}["lingoiitgn-hinge-human-generated"]
        self.assertEqual(hinge["rights_review"]["rights_status"], "upstream_noncommercial_and_component_rights_review_required")


if __name__ == "__main__":
    unittest.main(verbosity=2)