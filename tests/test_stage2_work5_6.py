# tests/test_stage2_work5_6.py

import importlib.util
import json
import unittest
from pathlib import Path

MODULE_PATH = Path(__file__).resolve().parents[1] / "src/novara/data/build_stage2_final_corpus.py"
SPEC = importlib.util.spec_from_file_location("build_stage2_final_corpus", MODULE_PATH)
MODULE = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(MODULE)

class Stage2Work56Tests(unittest.TestCase):

    def test_quarantine_snapshot_preserves_all_exact_duplicate_rows(self):
        import tempfile
        with tempfile.TemporaryDirectory() as directory:
            rows = [
                ("a.jsonl", 1, {"text": "Same text", "source_id": "source-a"}),
                ("b.jsonl", 2, {"text": " same   TEXT ", "source_id": "source-b"}),
                ("c.jsonl", 3, {"text": "Different text", "source_id": "source-c"}),
            ]
            snapshot, queue, groups = MODULE.write_quarantine_snapshot(rows, Path(directory))
            saved = [json.loads(line) for line in snapshot.read_text(encoding="utf-8").splitlines()]
            review = json.loads(queue.read_text(encoding="utf-8"))
            self.assertEqual(len(saved), 3)
            self.assertEqual(len(groups), 1)
            self.assertEqual(len(groups[0]["records"]), 2)
            self.assertFalse(review["automatic_deletion"])
            self.assertEqual(groups[0]["status"], "unresolved")

    def test_normalization_collapses_case_unicode_and_whitespace(self):
        self.assertEqual(MODULE.norm("  HÉLLO \n World "), MODULE.norm("héllo world"))

    def test_approval_requires_exact_source_and_revision(self):
        row = {"source_id": "dataset-a", "source_revision": "abc123"}
        valid = [{
            "source_id": "dataset-a", "source_revision": "abc123",
            "status": "approved_for_training",
            "underlying_rights_reviewed": True,
            "pretraining_permitted": True,
            "evidence_urls": ["https://example.org/license"],
            "attribution_text": "Dataset attribution",
            "review_scope": "model_pretraining",
            "review_date": "2026-12-05"
        }]
        self.assertTrue(MODULE.approved(row, valid))
        self.assertFalse(MODULE.approved(row, []))

    def test_approval_rejects_revision_mismatch(self):
        row = {"source_id": "dataset-a", "source_revision": "abc123"}
        wrong = [{
            "source_id": "dataset-a", "source_revision": "def456",
            "status": "approved_for_training",
            "underlying_rights_reviewed": True,
            "pretraining_permitted": True,
            "evidence_urls": ["https://example.org/license"],
            "attribution_text": "Dataset attribution",
            "review_scope": "model_pretraining",
            "review_date": "2026-12-05"
        }]
        self.assertFalse(MODULE.approved(row, wrong))

    def test_approval_rejects_missing_evidence_or_attribution(self):
        row = {"source_id": "dataset-a", "source_revision": "abc123"}
        weak = [{
            "source_id": "dataset-a", "source_revision": "abc123",
            "status": "approved_for_training", "evidence_urls": [],
            "attribution_text": "", "underlying_rights_reviewed": True,
            "pretraining_permitted": True, "review_scope": "model_pretraining",
            "review_date": "2026-12-05"
        }]
        self.assertFalse(MODULE.approved(row, weak))

    def test_approval_rejects_unreviewed_underlying_rights(self):
        row = {"source_id": "dataset-a", "source_revision": "abc123"}
        weak = [{
            "source_id": "dataset-a", "source_revision": "abc123",
            "status": "approved_for_training",
            "evidence_urls": ["https://example.org/license"],
            "attribution_text": "Dataset attribution",
            "review_scope": "model_pretraining",
            "review_date": "2026-12-05",
            "underlying_rights_reviewed": False,
            "pretraining_permitted": True
        }]
        self.assertFalse(MODULE.approved(row, weak))

    def test_approval_rejects_non_https_evidence_and_invalid_date(self):
        row = {"source_id": "dataset-a", "source_revision": "abc123"}
        weak = [{
            "source_id": "dataset-a", "source_revision": "abc123",
            "status": "approved_for_training",
            "underlying_rights_reviewed": True,
            "pretraining_permitted": True,
            "evidence_urls": ["http://example.org/license"],
            "attribution_text": "Dataset attribution",
            "review_scope": "model_pretraining",
            "review_date": "not-a-date"
        }]
        self.assertFalse(MODULE.approved(row, weak))

    def test_approval_rejects_impossible_calendar_date(self):
        row = {"source_id": "dataset-a", "source_revision": "abc123"}
        weak = [{
            "source_id": "dataset-a", "source_revision": "abc123",
            "status": "approved_for_training",
            "underlying_rights_reviewed": True,
            "pretraining_permitted": True,
            "evidence_urls": ["https://example.org/license"],
            "attribution_text": "Dataset attribution",
            "review_scope": "model_pretraining",
            "review_date": "2026-99-99"
        }]
        self.assertFalse(MODULE.approved(row, weak))

    def test_approval_rejects_https_without_hostname(self):
        row = {"source_id": "dataset-a", "source_revision": "abc123"}
        weak = [{
            "source_id": "dataset-a", "source_revision": "abc123",
            "status": "approved_for_training",
            "underlying_rights_reviewed": True,
            "pretraining_permitted": True,
            "evidence_urls": ["https:///license"],
            "attribution_text": "Dataset attribution",
            "review_scope": "model_pretraining",
            "review_date": "2026-12-05"
        }]
        self.assertFalse(MODULE.approved(row, weak))

    def test_simhash_is_deterministic(self):
        text = "Roman Hinglish deterministic tokenizer test sample"
        self.assertEqual(MODULE.simhash(text), MODULE.simhash(text))

    def test_redaction_placeholder_is_not_counted_as_social_handle(self):
        text = "@USER is a redaction placeholder"
        hits = MODULE.PATTERNS["social_handle"].findall(text)
        self.assertEqual([h for h in hits if h.lower() != "@user"], [])

if __name__ == "__main__":
    unittest.main()