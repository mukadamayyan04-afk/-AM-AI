import json
import tempfile
import unittest
from pathlib import Path

from novara.data.review_signoff import validate_review_register


def candidate(candidate_id, reviewed=False):
    row = {
        "candidate_id": candidate_id, "status": "unresolved", "decision": None,
        "split_a": "train", "split_b": "train",
        "sha256_a": "a" * 64, "sha256_b": "b" * 64,
    }
    if reviewed:
        row.update({
            "status": "reviewed",
            "decision": "retain_both",
            "reason": "Full records contain distinct factual details.",
            "reviewer": "Reviewer A",
            "reviewed_on": "2026-12-05",
            "review_evidence_url": "https://example.org/review/1",
            "review_language": "Gujarati",
            "reviewer_qualification": "Native-language reviewer",
            "reviewer_attestation": "I reviewed both complete source records and their context.",
        })
    return row


class ReviewSignoffTests(unittest.TestCase):
    def write_doc(self, decisions):
        temp = tempfile.NamedTemporaryFile("w", encoding="utf-8", suffix=".json", delete=False)
        json.dump({
            "schema_version": 2,
            "dataset_revision": "rev-a",
            "train_sha256": "c" * 64,
            "validation_sha256": "d" * 64,
            "audit_evidence": {
                "dataset_revision": "rev-a", "train_sha256": "c" * 64,
                "validation_sha256": "d" * 64, "candidate_pairs": len(decisions),
            },
            "decisions": decisions,
        }, temp)
        temp.close()
        self.addCleanup(Path(temp.name).unlink, missing_ok=True)
        return temp.name

    def test_unresolved_candidate_blocks_completion(self):
        path = self.write_doc([candidate(1)])
        report = validate_review_register(path, expected_total=1)
        self.assertFalse(report["valid"])
        self.assertEqual(report["unresolved_candidate_ids"], [1])

    def test_complete_attestation_passes(self):
        path = self.write_doc([candidate(1, reviewed=True)])
        report = validate_review_register(path, expected_total=1)
        self.assertTrue(report["valid"])

    def test_review_register_must_match_exact_dataset_revision_and_split_hashes(self):
        path = self.write_doc([candidate(1, reviewed=True)])
        report = validate_review_register(
            path, expected_total=1, expected_dataset_revisions=["different-rev"],
            expected_train_sha256="c" * 64, expected_validation_sha256="d" * 64,
        )
        # A mismatch is a hard integrity error, not a merely incomplete attestation.
        with self.assertRaisesRegex(ValueError, "dataset revision"):
            validate_review_register(
                path, expected_total=1, expected_dataset_revisions=["different-rev"],
                expected_train_sha256="c" * 64, expected_validation_sha256="d" * 64,
            )

    def test_missing_evidence_invalidates_attestation(self):
        row = candidate(1, reviewed=True)
        row["review_evidence_url"] = "http://example.org/review/1"
        path = self.write_doc([row])
        report = validate_review_register(path, expected_total=1)
        self.assertFalse(report["valid"])
        self.assertEqual(report["invalid_attestation_candidate_ids"], [1])


if __name__ == "__main__":
    unittest.main()
