import json
from pathlib import Path
import pytest
from novara.training.sft_data import prepare_sft


def write_jsonl(path, rows):
    path.write_text("".join(json.dumps(row, ensure_ascii=False) + "\n" for row in rows), encoding="utf-8")


def test_sft_deduplicates_and_masks_prompt(tmp_path):
    from novara.tokenizer import train_tokenizer
    corpus = tmp_path / "corpus.txt"
    corpus.write_text(("This is a long enough tokenizer training sentence. नमस्ते दुनिया।\n" * 20), encoding="utf-8")
    tok = tmp_path / "tok.json"
    train_tokenizer([corpus], tok, vocab_size=512, min_frequency=1)
    src = tmp_path / "instructions.jsonl"
    row = {"instruction": "Explain photosynthesis", "output": "Plants use light energy to make sugars."}
    write_jsonl(src, [row, row, {"instruction": "", "output": "bad"}])
    out = tmp_path / "sft.jsonl"
    report = prepare_sft(src, tok, out)
    item = json.loads(out.read_text().splitlines()[0])
    assert report["records_kept_total"] == 1
    assert report["exact_duplicates_removed"] == 1
    assert len(item["input_ids"]) == len(item["labels"])
    assert any(x != -100 for x in item["labels"])
    assert item["labels"][0] == -100


def test_sft_rejects_train_validation_leakage(tmp_path):
    from novara.tokenizer import train_tokenizer
    corpus = tmp_path / "corpus.txt"
    corpus.write_text("A sufficiently long tokenizer training sentence.\n" * 20, encoding="utf-8")
    tok = tmp_path / "tok.json"
    train_tokenizer([corpus], tok, vocab_size=512, min_frequency=1)
    row = {"instruction": "Define gravity", "output": "Gravity attracts masses."}
    train, val = tmp_path / "train.jsonl", tmp_path / "val.jsonl"
    write_jsonl(train, [row]); write_jsonl(val, [row])
    with pytest.raises(ValueError, match="leakage"):
        prepare_sft(train, tok, tmp_path / "prepared.jsonl", validation_input=val)


def test_sft_requires_provenance_when_requested(tmp_path):
    from novara.tokenizer import train_tokenizer
    corpus = tmp_path / "corpus.txt"
    corpus.write_text("A sufficiently long tokenizer training sentence.\n" * 20, encoding="utf-8")
    tok = tmp_path / "tok.json"
    train_tokenizer([corpus], tok, vocab_size=512, min_frequency=1)
    src = tmp_path / "data.jsonl"
    write_jsonl(src, [{"instruction": "Define orbit", "output": "A path around a body."}])
    with pytest.raises(ValueError, match="provenance"):
        prepare_sft(src, tok, tmp_path / "out.jsonl", require_provenance=True)