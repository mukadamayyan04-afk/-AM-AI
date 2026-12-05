import json
from novara.data.prepare import clean_text, prepare_dataset


def test_clean_text():
    assert clean_text("  नमस्ते   दुनिया  ") == "नमस्ते दुनिया"


def test_prepare_deduplicates_and_splits(tmp_path):
    source = tmp_path / "raw.txt"
    source.write_text(
        "This is a sufficiently long first sample.\n"
        "This is a sufficiently long first sample.\n"
        "A second sufficiently long sample for the dataset.\n",
        encoding="utf-8",
    )
    result = prepare_dataset(source, tmp_path / "out", source_id="test", license_name="CC0", validation_percent=20)
    assert result["counts"]["seen"] == 3
    assert result["counts"]["duplicates"] == 1
    assert result["counts"]["kept"] == 2
    rows = []
    for name in ("train.jsonl", "validation.jsonl"):
        rows.extend(json.loads(line) for line in (tmp_path / "out" / name).read_text().splitlines() if line)
    assert len(rows) == 2
    assert all(row["source_id"] == "test" for row in rows)


def test_prepare_huggingface_wrapped_jsonl(tmp_path):
    source = tmp_path / "hf.jsonl"
    source.write_text(
        '{"source_id":"sample","license":"MIT","row":{"english":"This is a sufficiently long English sample.","hindi":"यह एक पर्याप्त लंबा हिंदी नमूना है।"}}\n',
        encoding="utf-8",
    )
    result = prepare_dataset(source, tmp_path / "processed", text_columns=["english", "hindi"],
                             source_id="sample", license_name="MIT", validation_percent=0)
    assert result["counts"]["kept"] == 2
    assert set(result["language_record_counts"]) == {"english", "hindi"}