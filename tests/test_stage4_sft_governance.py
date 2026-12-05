import json
import pytest
from novara.tokenizer import train_tokenizer, NovaraTokenizer
from novara.training.sft_data import prepare_sft
from novara.training.sft_governance import validate_sft_admission


def _fixture(tmp_path):
    corpus = tmp_path / "corpus.txt"
    corpus.write_text("NOVARA tokenizer fixture with enough words. नमस्ते दुनिया।\n" * 30, encoding="utf-8")
    tokenizer_path = tmp_path / "tokenizer.json"
    train_tokenizer([corpus], tokenizer_path, vocab_size=512, min_frequency=1)
    source = "example-source"
    revision = "0123456789abcdef"
    train = tmp_path / "train.jsonl"
    validation = tmp_path / "validation.jsonl"
    def row(prompt, answer):
        return {"instruction": prompt, "output": answer, "source_id": source,
                "source_revision": revision, "license": "CC0-1.0"}
    train.write_text(json.dumps(row("Say hello", "Hello")) + "\n", encoding="utf-8")
    validation.write_text(json.dumps(row("Say goodbye", "Goodbye")) + "\n", encoding="utf-8")
    output = tmp_path / "sft.jsonl"
    manifest = prepare_sft(train, tokenizer_path, output, max_seq_len=64,
                           validation_input=validation, require_provenance=True)
    approvals = tmp_path / "approvals.json"
    approvals.write_text(json.dumps({"schema_version": 1, "approvals": [{
        "source_id": source, "source_revision": revision,
        "status": "approved_for_training", "underlying_rights_reviewed": True,
        "sft_permitted": True, "privacy_reviewed": True,
        "approved_licenses": ["CC0-1.0"],
        "evidence_urls": ["https://example.org/rights"],
        "attribution_text": "Example source attribution",
        "review_scope": "Exact source revision and supplied records",
        "review_date": "2026-12-05"
    }]}), encoding="utf-8")
    return output, output.with_name("sft.validation.jsonl"), output.with_suffix(".jsonl.manifest.json"), approvals, NovaraTokenizer(tokenizer_path), manifest


def test_sft_admission_checks_exact_provenance_and_hashes(tmp_path):
    train, validation, manifest_path, approvals, tokenizer, manifest = _fixture(tmp_path)
    report = validate_sft_admission(train, validation, tokenizer.metadata(), manifest_path, approvals)
    assert report["admitted"] is True
    assert report["train_records"] == 1
    assert report["validation_records"] == 1


def test_sft_admission_rejects_unapproved_source_revision(tmp_path):
    train, validation, manifest_path, approvals, tokenizer, manifest = _fixture(tmp_path)
    approvals.write_text(json.dumps({"schema_version": 1, "approvals": []}), encoding="utf-8")
    with pytest.raises(ValueError, match="lacks exact approved"):
        validate_sft_admission(train, validation, tokenizer.metadata(), manifest_path, approvals)


def test_sft_admission_rejects_tampered_encoded_split(tmp_path):
    train, validation, manifest_path, approvals, tokenizer, manifest = _fixture(tmp_path)
    train.write_text(train.read_text(encoding="utf-8") + "\n", encoding="utf-8")
    with pytest.raises(ValueError, match="SHA-256"):
        validate_sft_admission(train, validation, tokenizer.metadata(), manifest_path, approvals)



def test_sft_admission_rejects_license_not_in_approval(tmp_path):
    train, validation, manifest_path, approvals, tokenizer, manifest = _fixture(tmp_path)
    rows = [json.loads(line) for line in train.read_text(encoding="utf-8").splitlines()]
    rows[0]["license"] = "UNREVIEWED-LICENSE"
    train.write_text("\n".join(json.dumps(row) for row in rows) + "\n", encoding="utf-8")
    # Update the hash to isolate the per-record license approval gate.
    import hashlib
    manifest["outputs"]["train"]["sha256"] = hashlib.sha256(train.read_bytes()).hexdigest()
    manifest_path.write_text(json.dumps(manifest), encoding="utf-8")
    with pytest.raises(ValueError, match="license is not approved"):
        validate_sft_admission(train, validation, tokenizer.metadata(), manifest_path, approvals)



def test_sft_admission_rejects_exact_encoded_train_validation_leakage(tmp_path):
    train, validation, manifest_path, approvals, tokenizer, manifest = _fixture(tmp_path)
    validation.write_bytes(train.read_bytes())
    import hashlib
    manifest["outputs"]["validation"]["sha256"] = hashlib.sha256(validation.read_bytes()).hexdigest()
    manifest_path.write_text(json.dumps(manifest), encoding="utf-8")
    with pytest.raises(ValueError, match="train/validation SFT leakage"):
        validate_sft_admission(train, validation, tokenizer.metadata(), manifest_path, approvals)