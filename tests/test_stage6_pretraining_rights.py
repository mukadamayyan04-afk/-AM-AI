import json
import tempfile
import unittest
from pathlib import Path

from novara.data.pretraining_rights import validate_pretraining_rights


class PretrainingRightsTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.root = Path(self.temp.name)
        self.manifest = self.root / "manifest.json"
        self.approvals = self.root / "approvals.json"
        self.manifest.write_text(json.dumps({
            "source_id": "sample-source",
            "dataset_revisions": ["abc123"],
        }), encoding="utf-8")

    def write_approvals(self, approvals):
        self.approvals.write_text(json.dumps({
            "schema_version": 1, "approvals": approvals,
        }), encoding="utf-8")

    def approval(self):
        return {
            "source_id": "sample-source",
            "source_revision": "abc123",
            "status": "approved_for_training",
            "underlying_rights_reviewed": True,
            "pretraining_permitted": True,
            "evidence_urls": ["https://publisher.example/permission"],
            "attribution_text": "Required attribution",
            "review_scope": "This exact revision and model training",
            "review_date": "2026-12-05",
        }

    def test_empty_approval_register_blocks(self):
        self.write_approvals([])
        with self.assertRaisesRegex(ValueError, "No explicit publisher"):
            validate_pretraining_rights(self.manifest, self.approvals)

    def test_exact_revision_approval_passes(self):
        self.write_approvals([self.approval()])
        result = validate_pretraining_rights(self.manifest, self.approvals)
        self.assertTrue(result["approved"])

    def test_wrong_revision_does_not_pass(self):
        row = self.approval()
        row["source_revision"] = "different"
        self.write_approvals([row])
        with self.assertRaisesRegex(ValueError, "No explicit publisher"):
            validate_pretraining_rights(self.manifest, self.approvals)

    def test_non_https_evidence_is_rejected(self):
        row = self.approval()
        row["evidence_urls"] = ["http://publisher.example/permission"]
        self.write_approvals([row])
        with self.assertRaisesRegex(ValueError, "Malformed"):
            validate_pretraining_rights(self.manifest, self.approvals)


if __name__ == "__main__":
    unittest.main()
