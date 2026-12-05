from pathlib import Path
import pytest
from novara.bpe import NovaraCodec, train_bpe


def test_train_save_load_roundtrip(tmp_path: Path):
    corpus = tmp_path / "corpus.txt"
    corpus.write_text("Hello world. नमस्ते दुनिया।\nमराठी भाषा आणि हिंदी भाषा.\n", encoding="utf-8")
    path = tmp_path / "bpe.json"
    train_bpe([corpus], path, vocab_size=512, min_frequency=1)
    codec = NovaraCodec(path)
    sample = "Hello नमस्ते दुनिया मराठी"
    ids = codec.encode(sample)
    assert ids and codec.decode(ids) == sample
    assert codec.pad_id is not None and codec.bos_id is not None


def test_empty_input_rejected(tmp_path: Path):
    with pytest.raises(ValueError):
        train_bpe([], tmp_path / "bpe.json")