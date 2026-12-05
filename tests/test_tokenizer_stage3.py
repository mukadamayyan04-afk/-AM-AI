import json
from pathlib import Path
from types import SimpleNamespace

import pytest

from novara.tokenizer import NovaraTokenizer, train_tokenizer, validate_tokenizer_config
from novara.training.data import encode_jsonl


def make_tokenizer(tmp_path: Path):
    corpus = tmp_path / "corpus.txt"
    corpus.write_text(("NOVARA integration test नमस्ते bro kya haal hai\n" * 30), encoding="utf-8")
    path = tmp_path / "tokenizer.json"
    train_tokenizer([corpus], path, vocab_size=512, min_frequency=1)
    return path


def test_tokenizer_identity_and_model_config_contract(tmp_path):
    path = make_tokenizer(tmp_path)
    tokenizer = NovaraTokenizer(path)
    config = SimpleNamespace(vocab_size=tokenizer.vocab_size)
    identity = validate_tokenizer_config(tokenizer, config)
    assert identity["format"] == "novara-byte-bpe-v2"
    assert len(identity["sha256"]) == 64
    assert identity["vocab_size"] == tokenizer.vocab_size
    assert identity["special_token_ids"] == {
        "pad": 0, "unk": 1, "bos": 2, "eos": 3,
        "sep": 4, "user": 5, "assistant": 6,
    }


def test_tokenizer_model_vocab_mismatch_fails_closed(tmp_path):
    path = make_tokenizer(tmp_path)
    tokenizer = NovaraTokenizer(path)
    with pytest.raises(ValueError, match="does not match"):
        validate_tokenizer_config(tokenizer, SimpleNamespace(vocab_size=513))


def test_encoded_dataset_manifest_records_exact_tokenizer_identity(tmp_path):
    path = make_tokenizer(tmp_path)
    source = tmp_path / "records.jsonl"
    source.write_text(json.dumps({"text": "NOVARA multilingual नमस्ते"}) + "\n", encoding="utf-8")
    output = tmp_path / "tokens.bin"
    manifest = encode_jsonl(str(source), str(path), str(output))
    tokenizer = NovaraTokenizer(path)
    assert manifest["tokenizer_identity"] == tokenizer.metadata()
    assert manifest["max_token_id"] < tokenizer.vocab_size
    assert manifest["token_count"] > 0


def test_special_token_ids_are_part_of_integration_contract(tmp_path):
    path = make_tokenizer(tmp_path)
    payload = json.loads(path.read_text(encoding="utf-8"))
    payload["special_tokens"]["[ASSISTANT]"] = 7
    path.write_text(json.dumps(payload), encoding="utf-8")
    tokenizer = NovaraTokenizer(path)
    with pytest.raises(ValueError, match="special-token ID mismatch"):
        validate_tokenizer_config(tokenizer, SimpleNamespace(vocab_size=tokenizer.vocab_size))