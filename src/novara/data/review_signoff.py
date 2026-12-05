"""Fail-closed validation for the 314-pair human duplicate-review register.

This module validates attestations; it does not perform or simulate human review.
"""
from __future__ import annotations

import argparse
import json
from datetime import date
from pathlib import Path
from urllib.parse import urlparse

DECISIONS = {"retain_both", "drop_a", "drop_b"}
REQUIRED_ATTESTATION = "I reviewed both complete source records and their context."


def _nonempty(value):
    return isinstance(value, str) and bool(value.strip())


def validate_review_register(path: str | Path, expected_total: int = 314, *,
                             expected_dataset_revisions=None,
                             expected_train_sha256=None,
                             expected_validation_sha256=None) -> dict:
    doc = json.loads(Path(path).read_text(encoding="utf-8"))
    if doc.get("schema_version") != 2:
        raise ValueError("Review register must use schema_version=2")

    # Bind reviewer decisions to the exact data derivative being finalized.
    revisions = doc.get("dataset_revision")
    if expected_dataset_revisions is not None and (
        not isinstance(revisions, str) or [revisions] != list(expected_dataset_revisions)
    ):
        raise ValueError("Human review register dataset revision does not match corpus manifest")
    for field, expected in (("train_sha256", expected_train_sha256),
                            ("validation_sha256", expected_validation_sha256)):
        value = doc.get(field)
        if expected is not None and value != expected:
            raise ValueError(f"Human review register {field} does not match corpus manifest")
    evidence = doc.get("audit_evidence")
    if not isinstance(evidence, dict):
        raise ValueError("Review register must contain pinned full-audit evidence")
    if expected_dataset_revisions is not None and evidence.get("dataset_revision") != revisions:
        raise ValueError("Review register audit evidence revision mismatch")
    if expected_train_sha256 is not None and evidence.get("train_sha256") != expected_train_sha256:
        raise ValueError("Review register audit evidence train hash mismatch")
    if expected_validation_sha256 is not None and evidence.get("validation_sha256") != expected_validation_sha256:
        raise ValueError("Review register audit evidence validation hash mismatch")
    if evidence.get("candidate_pairs") != expected_total:
        raise ValueError("Review register audit evidence candidate count mismatch")
    decisions = doc.get("decisions")
    if not isinstance(decisions, list) or len(decisions) != expected_total:
        raise ValueError(f"Expected exactly {expected_total} candidate decisions")
    ids = set()
    pairs = set()
    unresolved = []
    invalid = []
    for item in decisions:
        candidate_id = item.get("candidate_id") if isinstance(item, dict) else None
        if type(candidate_id) is not int or candidate_id in ids:
            raise ValueError("Candidate IDs must be unique integers")
        ids.add(candidate_id)
        split_a, split_b = item.get("split_a"), item.get("split_b")
        hash_a, hash_b = item.get("sha256_a"), item.get("sha256_b")
        if split_a not in {"train", "validation"} or split_b not in {"train", "validation"}:
            raise ValueError("Every review candidate must identify its source split pair")
        if not all(isinstance(value, str) and len(value) == 64
                   and all(ch in "0123456789abcdef" for ch in value)
                   for value in (hash_a, hash_b)):
            raise ValueError("Every review candidate must contain lowercase SHA-256 record hashes")
        pair_key = (split_a, hash_a, split_b, hash_b)
        reverse_key = (split_b, hash_b, split_a, hash_a)
        if pair_key in pairs or reverse_key in pairs:
            raise ValueError("Duplicate candidate pair in human review register")
        pairs.add(pair_key)
        if item.get("status") != "reviewed":
            unresolved.append(candidate_id)
            continue
        decision = item.get("decision")
        reason = item.get("reason")
        reviewer = item.get("reviewer")
        reviewed_on = item.get("reviewed_on")
        evidence_url = item.get("review_evidence_url")
        language = item.get("review_language")
        qualification = item.get("reviewer_qualification")
        attestation = item.get("reviewer_attestation")
        parsed = urlparse(evidence_url) if isinstance(evidence_url, str) else None
        try:
            parsed_date = date.fromisoformat(reviewed_on)
            date_ok = parsed_date.isoformat() == reviewed_on
        except (TypeError, ValueError):
            date_ok = False
        valid = (
            decision in DECISIONS
            and _nonempty(reason)
            and _nonempty(reviewer)
            and _nonempty(language)
            and _nonempty(qualification)
            and _nonempty(attestation)
            and REQUIRED_ATTESTATION in attestation
            and parsed is not None and parsed.scheme == "https" and bool(parsed.hostname)
            and date_ok
        )
        if not valid:
            invalid.append(candidate_id)
    expected_ids = set(range(1, expected_total + 1))
    if ids != expected_ids:
        raise ValueError("Candidate IDs must be the contiguous expected range")
    return {
        "valid": not unresolved and not invalid,
        "total": expected_total,
        "reviewed": expected_total - len(unresolved),
        "unresolved_candidate_ids": unresolved,
        "invalid_attestation_candidate_ids": invalid,
        "policy": "Qualified human sign-off only; AI triage is not a human decision.",
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("register", nargs="?", default="docs/reports/indiccorp_near_duplicate_review_register.json")
    parser.add_argument("--expected-total", type=int, default=314)
    args = parser.parse_args()
    report = validate_review_register(args.register, args.expected_total)
    print(json.dumps(report, indent=2))
    if not report["valid"]:
        raise SystemExit(2)


if __name__ == "__main__":
    main()
