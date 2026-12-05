import hashlib
import json
from pathlib import Path

import pytest

from novara.training.pretrain import validate_dataset_manifest


def _hash(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def test_dataset_manifest_hash_gate(tmp_path):
    train = tmp_path / "train.jsonl"
    val = tmp_path / "validation.jsonl"
    train.write_text(json.dumps({"text": "A valid sufficiently long training record.", "source_id": "s", "license": "MIT", "sha256": "x"}) + "\n")
    val.write_text(json.dumps({"text": "A separate sufficiently long validation record.", "source_id": "s", "license": "MIT", "sha256": "y"}) + "\n")
    manifest = tmp_path / "manifest.json"
    manifest.write_text(json.dumps({
        "schema_version": 3, "source_id": "fixture", "dataset_revisions": ["abc"],
        "license": "MIT", "counts": {"train_records": 1, "validation_records": 1},
        "outputs": {"train": {"sha256": _hash(train)}, "validation": {"sha256": _hash(val)}}
    }))
    result = validate_dataset_manifest(manifest, train, val)
    assert result["source_id"] == "fixture"
    assert result["train_sha256"] == _hash(train)


def test_dataset_manifest_rejects_tampered_split(tmp_path):
    train = tmp_path / "train.jsonl"
    val = tmp_path / "validation.jsonl"
    train.write_text("{}\n")
    val.write_text("{}\n")
    manifest = tmp_path / "manifest.json"
    manifest.write_text(json.dumps({
        "schema_version": 3, "counts": {"train_records": 1, "validation_records": 1},
        "outputs": {"train": {"sha256": "wrong"}, "validation": {"sha256": _hash(val)}}
    }))
    with pytest.raises(ValueError, match="SHA-256"):
        validate_dataset_manifest(manifest, train, val)