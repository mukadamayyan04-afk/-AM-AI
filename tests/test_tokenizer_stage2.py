from pathlib import Path

from novara.bpe import NovaraCodec, train_bpe
from novara.tokenizer import NovaraTokenizer


def test_native_multilingual_and_code_roundtrip(tmp_path: Path):
    corpus = tmp_path / "multilingual.jsonl"
    corpus.write_text(
        '{"english":"Hello world","hindi":"नमस्ते दुनिया","marathi":"मराठी भाषा",'
        '"roman_hinglish":"Bro kya haal hai","tamil":"வணக்கம் உலகம்",'
        '"code":"def add(a, b): return a + b"}\n',
        encoding="utf-8",
    )
    path = tmp_path / "native.json"
    train_bpe([corpus], path, vocab_size=600, min_frequency=1)
    tokenizer = NovaraTokenizer(path)
    samples = [
        "Hello world!",
        "नमस्ते दुनिया",
        "मराठी भाषा",
        "Bro kya haal hai",
        "வணக்கம் உலகம்",
        "def add(a, b): return a + b",
        "x = {'key': [1, 2, 3]} # code",
        "नमस्ते\u200d दुनिया",
    ]
    for sample in samples:
        ids = tokenizer.encode(sample)
        assert tokenizer.decode(ids) == sample
    wrapped = tokenizer.encode("hello", add_special_tokens=True)
    assert wrapped[0] == tokenizer.bos_token_id
    assert wrapped[-1] == tokenizer.eos_token_id


def test_code_files_are_ingested(tmp_path: Path):
    source = tmp_path / "example.py"
    source.write_text("def greet(name):\n    return f'Hello {name}'\n", encoding="utf-8")
    payload = train_bpe([source], tmp_path / "code.json", vocab_size=400, min_frequency=1)
    assert payload["field_record_counts"]["py"] == 2
    assert payload["actual_vocab_size"] >= 263


def test_vocab_ids_are_contiguous_and_unique(tmp_path: Path):
    corpus = tmp_path / "corpus.txt"
    corpus.write_text(("NOVARA tokenizer multilingual Hindi मराठी Hinglish code 123!\n" * 50), encoding="utf-8")
    path = tmp_path / "tokenizer.json"
    payload = train_bpe([corpus], path, vocab_size=400, min_frequency=1)
    tokenizer = NovaraCodec(path)
    ids = list(tokenizer.vocab.values()) + list(tokenizer.special_ids.values())
    assert len(ids) == len(set(ids))
    assert sorted(ids) == list(range(tokenizer.vocab_size))


def test_per_language_quality_report(tmp_path: Path):
    from novara.tokenizer_quality import evaluate
    corpus = tmp_path / "quality.jsonl"
    corpus.write_text(
        '{"language":"en","text":"Hello world"}\n'
        '{"language":"hi","text":"नमस्ते दुनिया"}\n'
        '{"language":"hinglish","text":"Bro kya haal hai"}\n',
        encoding="utf-8",
    )
    path = tmp_path / "quality-tokenizer.json"
    train_bpe([corpus], path, vocab_size=400, min_frequency=1)
    report = evaluate(str(path), str(corpus))
    assert report["records_evaluated"] == 3
    assert set(report["languages"]) == {"en", "hi", "hinglish"}
    assert all(item["round_trip"] == "PASS" for item in report["languages"].values())