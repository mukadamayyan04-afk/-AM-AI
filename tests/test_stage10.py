import json
import pytest
from novara.bpe import NovaraCodec, train_bpe

def test_train_bpe_reads_jsonl_bilingual_columns(tmp_path):
    corpus = tmp_path / "corpus.jsonl"
    corpus.write_text(json.dumps({"text": "Hello world and language modeling."}) + "\n" +
                      json.dumps({"text": "नमस्ते दुनिया और भाषा मॉडलिंग।"}) + "\n", encoding="utf-8")
    path = tmp_path / "tokenizer.json"
    train_bpe([corpus], path, vocab_size=512, min_frequency=1)
    codec = NovaraCodec(path)
    assert codec.vocab_size >= 256
    assert codec.decode(codec.encode("Hello नमस्ते")) == "Hello नमस्ते"

def test_bilingual_group_stays_in_one_split(tmp_path):
    from novara.data.prepare import prepare_dataset
    source = tmp_path / "paired.jsonl"
    source.write_text(json.dumps({"source_id":"s","license":"MIT","revision":"abc",
        "dataset":"demo","row":{"english":"A sufficiently long English sentence for this test.",
                                 "hindi":"यह इस परीक्षण के लिए एक पर्याप्त लंबा हिंदी वाक्य है।"}}, ensure_ascii=False)+"\n",encoding="utf-8")
    result = prepare_dataset(source,tmp_path/"out",text_columns=["english","hindi"],
                             source_id="demo",license_name="MIT",validation_percent=50-1)
    train = [json.loads(x) for x in (tmp_path/"out"/"train.jsonl").read_text().splitlines() if x]
    val = [json.loads(x) for x in (tmp_path/"out"/"validation.jsonl").read_text().splitlines() if x]
    rows = train + val
    assert len(rows) == 2
    assert len({r["group_sha256"] for r in rows}) == 1
    assert len(train) == 0 or len(val) == 0
    manifest=json.loads((tmp_path/"out"/"dataset_manifest.json").read_text())
    assert manifest["dataset_revisions"] == ["abc"]