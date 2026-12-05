import json
import hashlib
import tempfile
import unittest
from pathlib import Path

from novara.data.finalize_corpus import finalize_corpus


class CorpusFinalizationTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.root = Path(self.temp.name)
        self.train = self.root / "train.jsonl"
        self.validation = self.root / "validation.jsonl"
        self.train.write_text("", encoding="utf-8")
        self.validation.write_text("", encoding="utf-8")
        self.manifest = self.root / "dataset_manifest.json"
        self.manifest.write_text(json.dumps({
            "schema_version": 3,
            "source_id": "source-a",
            "dataset_revisions": ["rev-a"],
            "counts": {"train_records": 1, "validation_records": 1},
            "outputs": {
                "train": {"sha256": hashlib.sha256(b"").hexdigest()},
                "validation": {"sha256": hashlib.sha256(b"").hexdigest()},
            },
        }), encoding="utf-8")
        self.review = self.root / "review.json"
        self.rights = self.root / "rights.json"
        self.output = self.root / "final_manifest.json"

    def write_review(self, reviewed):
        row = {
            "candidate_id": 1, "status": "unresolved", "decision": None,
            "split_a": "train", "split_b": "train",
            "sha256_a": "a" * 64, "sha256_b": "b" * 64,
        }
        if reviewed:
            row.update({
                "status": "reviewed", "decision": "retain_both",
                "reason": "The two source records differ in meaning.",
                "reviewer": "Qualified reviewer", "reviewed_on": "2026-12-05",
                "review_evidence_url": "https://example.org/review/1",
                "review_language": "English",
                "reviewer_qualification": "Native-language reviewer",
                "reviewer_attestation": "I reviewed both complete source records and their context.",
            })
        self.review.write_text(json.dumps({
            "schema_version": 2,
            "dataset_revision": "rev-a",
            "train_sha256": hashlib.sha256(b"").hexdigest(),
            "validation_sha256": hashlib.sha256(b"").hexdigest(),
            "audit_evidence": {
                "dataset_revision": "rev-a",
                "train_sha256": hashlib.sha256(b"").hexdigest(),
                "validation_sha256": hashlib.sha256(b"").hexdigest(),
                "candidate_pairs": 1,
            },
            "decisions": [row],
        }), encoding="utf-8")

    def test_unresolved_human_review_blocks_finalization(self):
        self.write_review(False)
        self.rights.write_text(json.dumps({"schema_version": 1, "approvals": []}), encoding="utf-8")
        with self.assertRaisesRegex(ValueError, "Human duplicate review incomplete"):
            finalize_corpus(self.train, self.validation, self.manifest, self.review,
                            self.rights, self.output, expected_review_total=1)
        self.assertFalse(self.output.exists())

    def test_empty_splits_cannot_be_finalized_as_production(self):
        manifest = json.loads(self.manifest.read_text(encoding="utf-8"))
        manifest["counts"] = {"train_records": 0, "validation_records": 0}
        self.manifest.write_text(json.dumps(manifest), encoding="utf-8")
        self.write_review(True)
        approval = {
            "source_id": "source-a", "source_revision": "rev-a",
            "status": "approved_for_training",
            "underlying_rights_reviewed": True, "pretraining_permitted": True,
            "evidence_urls": ["https://publisher.example/permission"],
            "attribution_text": "Attribution required by publisher",
            "review_scope": "Exact immutable revision and pretraining",
            "review_date": "2026-12-05",
        }
        self.rights.write_text(json.dumps({
            "schema_version": 1, "approvals": [approval],
        }), encoding="utf-8")
        with self.assertRaisesRegex(ValueError, "train split must contain"):
            finalize_corpus(self.train, self.validation, self.manifest, self.review,
                            self.rights, self.output, expected_review_total=1)
        self.assertFalse(self.output.exists())

    def test_missing_publisher_approval_blocks_after_human_review(self):
        self.write_review(True)
        self.rights.write_text(json.dumps({"schema_version": 1, "approvals": []}), encoding="utf-8")
        with self.assertRaisesRegex(ValueError, "No explicit publisher"):
            finalize_corpus(self.train, self.validation, self.manifest, self.review,
                            self.rights, self.output, expected_review_total=1)
        self.assertFalse(self.output.exists())


if __name__ == "__main__":
    unittest.main()
