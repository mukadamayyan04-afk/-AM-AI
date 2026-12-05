from pathlib import Path

import pytest

from novara.tokenizer import NovaraTokenizer, train_tokenizer


def test_train_save_load_roundtrip(tmp_path: Path):
    corpus = tmp_path / "corpus.txt"
    corpus.write_text(
        "Hello world. नमस्ते दुनिया। This is NOVARA.\n"
        "नमस्ते दुनिया। Hello again!\n"
        "मराठी भाषा आणि हिंदी भाषा.\n",
        encoding="utf-8",
    )
    path = tmp_path / "tokenizer.json"
    train_tokenizer([corpus], path, vocab_size=512, min_frequency=1)
    tokenizer = NovaraTokenizer(path)
    sample = "Hello नमस्ते दुनिया मराठी"
    ids = tokenizer.encode(sample)
    assert ids
    assert tokenizer.decode(ids) == sample
    assert tokenizer.pad_token_id is not None
    assert tokenizer.bos_token_id is not None


def test_empty_input_rejected(tmp_path: Path):
    with pytest.raises(ValueError):
        train_tokenizer([], tmp_path / "tokenizer.json")