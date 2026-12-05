"""Exact source/revision rights admission for foundation-model pretraining."""
from __future__ import annotations

import json
from datetime import date
from pathlib import Path
from urllib.parse import urlsplit


def _valid_https(value: object) -> bool:
    if not isinstance(value, str) or value != value.strip():
        return False
    try:
        parsed = urlsplit(value)
        return parsed.scheme == "https" and bool(parsed.hostname)
    except ValueError:
        return False


def _valid_approval(item: object) -> bool:
    if not isinstance(item, dict):
        return False
    required_strings = ("source_id", "source_revision", "attribution_text", "review_scope")
    if not all(isinstance(item.get(key), str) and item[key].strip() for key in required_strings):
        return False
    if item.get("status") != "approved_for_training":
        return False
    if item.get("underlying_rights_reviewed") is not True or item.get("pretraining_permitted") is not True:
        return False
    urls = item.get("evidence_urls")
    if not isinstance(urls, list) or not urls or not all(_valid_https(url) for url in urls):
        return False
    review_date = item.get("review_date")
    try:
        if not isinstance(review_date, str) or date.fromisoformat(review_date).isoformat() != review_date:
            return False
    except ValueError:
        return False
    return True


def validate_pretraining_rights(manifest_path: str | Path,
                                approvals_path: str | Path = "data/rights_approvals.json") -> dict:
    manifest = json.loads(Path(manifest_path).read_text(encoding="utf-8"))
    source_id = manifest.get("source_id")
    revisions = manifest.get("dataset_revisions")
    if not isinstance(source_id, str) or not source_id.strip():
        raise ValueError("Dataset manifest must identify its source_id")
    if not isinstance(revisions, list) or not revisions or not all(
        isinstance(revision, str) and revision.strip() for revision in revisions
    ):
        raise ValueError("Dataset manifest must pin every immutable source revision")
    approvals_doc = json.loads(Path(approvals_path).read_text(encoding="utf-8"))
    if approvals_doc.get("schema_version") != 1 or not isinstance(approvals_doc.get("approvals"), list):
        raise ValueError("Invalid pretraining rights approval register")
    indexed = {}
    for item in approvals_doc["approvals"]:
        if not _valid_approval(item):
            raise ValueError("Malformed or incomplete rights approval; refusing pretraining")
        key = (item["source_id"], item["source_revision"])
        if key in indexed:
            raise ValueError(f"Duplicate rights approval for {key[0]}@{key[1]}")
        indexed[key] = item
    missing = [revision for revision in revisions if (source_id, revision) not in indexed]
    if missing:
        raise ValueError(
            "No explicit publisher/source-owner pretraining approval for exact revision(s): "
            + ", ".join(missing)
        )
    return {
        "approved": True,
        "source_id": source_id,
        "source_revisions": sorted(revisions),
        "approvals_sha256": __import__("hashlib").sha256(
            Path(approvals_path).read_bytes()
        ).hexdigest(),
    }
