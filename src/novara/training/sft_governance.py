"""Fail-closed admission checks for supervised fine-tuning datasets."""
from __future__ import annotations

import hashlib
import json
from datetime import date
from pathlib import Path
from urllib.parse import urlparse


def sha256_file(path: str | Path) -> str:
    digest = hashlib.sha256()
    with Path(path).open("rb") as stream:
        for block in iter(lambda: stream.read(1024 * 1024), b""):
            digest.update(block)
    return digest.hexdigest()


def _approved_entry(entry: dict) -> bool:
    required = ("source_id", "source_revision", "status", "underlying_rights_reviewed",
                "sft_permitted", "privacy_reviewed", "approved_licenses", "evidence_urls", "attribution_text",
                "review_scope", "review_date")
    if not isinstance(entry, dict) or any(key not in entry for key in required):
        return False
    if not all(isinstance(entry.get(key), str) and entry[key].strip()
               for key in ("source_id", "source_revision", "attribution_text", "review_scope")):
        return False
    if entry["status"] != "approved_for_training":
        return False
    if not all(entry[key] is True for key in
               ("underlying_rights_reviewed", "sft_permitted", "privacy_reviewed")):
        return False
    if not isinstance(entry["approved_licenses"], list) or not entry["approved_licenses"] or not all(
            isinstance(value, str) and value.strip() for value in entry["approved_licenses"]):
        return False
    if not isinstance(entry["evidence_urls"], list) or not entry["evidence_urls"]:
        return False
    for value in entry["evidence_urls"]:
        parsed = urlparse(value) if isinstance(value, str) else None
        if not parsed or parsed.scheme != "https" or not parsed.hostname:
            return False
    try:
        parsed_date = date.fromisoformat(entry["review_date"])
        if parsed_date.isoformat() != entry["review_date"]:
            return False
    except (TypeError, ValueError):
        return False
    return True


def validate_sft_admission(train_jsonl, validation_jsonl, tokenizer_metadata,
                           manifest_path, approvals_path) -> dict:
    """Verify encoded split hashes, counts, tokenizer identity and source approvals."""
    manifest_path, approvals_path = Path(manifest_path), Path(approvals_path)
    manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
    if manifest.get("schema_version") != 4:
        raise ValueError("SFT manifest must use schema_version=4")
    if manifest.get("provenance_policy") != "source_id/source_revision/license required":
        raise ValueError("SFT data must be prepared with complete per-record provenance")
    train_path = Path(train_jsonl)
    train_hash = sha256_file(train_path)
    outputs = manifest.get("outputs", {})
    if outputs.get("train", {}).get("sha256") != train_hash:
        raise ValueError("SFT train output SHA-256 does not match its manifest")
    if manifest.get("tokenizer_identity") != tokenizer_metadata:
        raise ValueError("SFT manifest tokenizer identity does not match active tokenizer")
    if manifest.get("train_records") != manifest.get("records_kept"):
        raise ValueError("SFT manifest train record count is inconsistent")
    validation_hash = None
    if validation_jsonl:
        validation_path = Path(validation_jsonl)
        validation_hash = sha256_file(validation_path)
        if outputs.get("validation", {}).get("sha256") != validation_hash:
            raise ValueError("SFT validation output SHA-256 does not match its manifest")
        if not manifest.get("validation_records", 0):
            raise ValueError("SFT validation split is empty")
    elif manifest.get("validation_records", 0):
        raise ValueError("Manifest records a validation split but no validation file was supplied")

    approvals_doc = json.loads(approvals_path.read_text(encoding="utf-8"))
    if approvals_doc.get("schema_version") != 1 or not isinstance(approvals_doc.get("approvals"), list):
        raise ValueError("Invalid SFT rights approval register")
    approvals = {}
    for item in approvals_doc["approvals"]:
        if not _approved_entry(item):
            raise ValueError("Malformed or incomplete SFT source approval; refusing admission")
        key = (item["source_id"], item["source_revision"])
        if key in approvals:
            raise ValueError("Duplicate SFT source approval")
        approvals[key] = item

    observed_sources = {}
    train_record_hashes = set()
    def inspect_split(path, expected_count, split_name):
        count = 0
        with Path(path).open(encoding="utf-8") as stream:
            for line_no, line in enumerate(stream, 1):
                if not line.strip():
                    continue
                try:
                    row = json.loads(line)
                except json.JSONDecodeError as exc:
                    raise ValueError(f"Invalid encoded SFT JSONL at {path}:{line_no}") from exc
                if not isinstance(row, dict):
                    raise ValueError(f"Invalid encoded SFT row at {path}:{line_no}")
                source_id, revision, license_name = row.get("source_id"), row.get("source_revision"), row.get("license")
                if not all(isinstance(value, str) and value.strip() for value in (source_id, revision, license_name)):
                    raise ValueError(f"Missing per-record SFT provenance at {path}:{line_no}")
                key = (source_id, revision)
                if key not in approvals:
                    raise ValueError(f"SFT source/revision lacks exact approved rights clearance: {source_id}@{revision}")
                if license_name not in approvals[key]["approved_licenses"]:
                    raise ValueError(f"SFT license is not approved for {source_id}@{revision}: {license_name}")
                record_key = hashlib.sha256(json.dumps(
                    {"input_ids": row.get("input_ids"), "labels": row.get("labels")},
                    sort_keys=True, separators=(",", ":")).encode("utf-8")).hexdigest()
                if split_name == "train":
                    train_record_hashes.add(record_key)
                elif record_key in train_record_hashes:
                    raise ValueError("Exact encoded train/validation SFT leakage detected")
                observed_sources[f"{source_id}@{revision}"] = observed_sources.get(f"{source_id}@{revision}", 0) + 1
                count += 1
        if count != expected_count:
            raise ValueError(f"SFT record count mismatch for {path}: expected {expected_count}, got {count}")

    inspect_split(train_path, manifest.get("train_records", -1), "train")
    if validation_jsonl:
        inspect_split(validation_jsonl, manifest.get("validation_records", -1), "validation")
    if observed_sources != manifest.get("source_revisions"):
        raise ValueError("SFT manifest source/revision counts do not match encoded records")
    return {
        "admitted": True,
        "train_sha256": train_hash,
        "validation_sha256": validation_hash,
        "manifest_sha256": sha256_file(manifest_path),
        "approvals_sha256": sha256_file(approvals_path),
        "approved_sources": sorted(observed_sources),
        "train_records": manifest["train_records"],
        "validation_records": manifest.get("validation_records", 0),
    }