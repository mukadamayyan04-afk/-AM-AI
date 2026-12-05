"""Tokenize prepared NOVARA JSONL records into compact uint32 token streams."""
import argparse
import json
from pathlib import Path
import numpy as np
from ..tokenizer import NovaraTokenizer


def encode_jsonl(input_path: str, tokenizer_path: str, output_path: str,
                 text_key: str = "text", max_records: int | None = None) -> dict:
    tokenizer = NovaraTokenizer(tokenizer_path)
    target = Path(output_path)
    target.parent.mkdir(parents=True, exist_ok=True)
    count = 0
    records_seen = 0
    max_token_id = -1
    with target.open("wb") as out, Path(input_path).open("r", encoding="utf-8") as src:
        for line in src:
            if not line.strip():
                continue
            row = json.loads(line)
            text = row.get(text_key)
            if not isinstance(text, str) or not text.strip():
                continue
            ids = tokenizer.encode(text)
            if not ids:
                continue
            if min(ids) < 0 or max(ids) >= tokenizer.vocab_size:
                raise ValueError("Tokenizer emitted an ID outside its declared vocabulary")
            max_token_id = max(max_token_id, max(ids))
            np.asarray(ids, dtype=np.uint32).tofile(out)
            count += len(ids)
            records_seen += 1
            if max_records is not None and records_seen >= max_records:
                break
    manifest = {
        "schema_version": 1,
        "input": str(input_path),
        "tokenizer": str(tokenizer_path),
        "tokenizer_vocab_size": tokenizer.vocab_size,
        "tokenizer_identity": tokenizer.metadata(),
        "max_token_id": max_token_id,
        "dtype": "uint32",
        "token_count": count,
        "records_encoded": records_seen,
        "output": str(target),
    }
    target.with_suffix(target.suffix + ".json").write_text(
        json.dumps(manifest, indent=2), encoding="utf-8"
    )
    return manifest


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--input", required=True)
    p.add_argument("--tokenizer", required=True)
    p.add_argument("--output", required=True)
    p.add_argument("--text-key", default="text")
    p.add_argument("--max-records", type=int)
    a = p.parse_args()
    print(json.dumps(encode_jsonl(a.input, a.tokenizer, a.output,
                                  a.text_key, a.max_records), indent=2))


if __name__ == "__main__":
    main()