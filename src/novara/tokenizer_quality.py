"""Measure per-language token fertility and UTF-8 round-trip quality."""
import argparse
import json
from collections import defaultdict
from pathlib import Path

from .bpe import normalize_text
from .tokenizer import NovaraTokenizer


def evaluate(tokenizer_path: str, input_jsonl: str, text_key: str = "text",
             language_key: str = "language", max_records: int | None = None) -> dict:
    tokenizer = NovaraTokenizer(tokenizer_path)
    stats = defaultdict(lambda: {
        "records": 0, "characters": 0, "utf8_bytes": 0, "tokens": 0,
        "round_trip_failures": 0, "max_tokens_in_record": 0,
    })
    total = 0
    with Path(input_jsonl).open("r", encoding="utf-8") as handle:
        for line in handle:
            if not line.strip():
                continue
            item = json.loads(line)
            row = item.get("row") if isinstance(item, dict) and isinstance(item.get("row"), dict) else item
            if not isinstance(row, dict):
                continue
            text = row.get(text_key)
            if not isinstance(text, str) or not text:
                continue
            language = str(row.get(language_key, "und"))
            normalized = normalize_text(text)
            ids = tokenizer.encode(text)
            decoded = tokenizer.decode(ids)
            record = stats[language]
            record["records"] += 1
            record["characters"] += len(normalized)
            record["utf8_bytes"] += len(normalized.encode("utf-8"))
            record["tokens"] += len(ids)
            record["max_tokens_in_record"] = max(record["max_tokens_in_record"], len(ids))
            if decoded != normalized:
                record["round_trip_failures"] += 1
            total += 1
            if max_records is not None and total >= max_records:
                break

    languages = {}
    for language, record in sorted(stats.items()):
        chars = record["characters"]
        tokens = record["tokens"]
        languages[language] = {
            **record,
            "tokens_per_character": round(tokens / chars, 5) if chars else None,
            "characters_per_token": round(chars / tokens, 5) if tokens else None,
            "utf8_bytes_per_token": round(record["utf8_bytes"] / tokens, 5) if tokens else None,
            "round_trip": "PASS" if record["round_trip_failures"] == 0 else "FAIL",
        }
    return {
        "tokenizer": str(tokenizer_path),
        "vocab_size": tokenizer.vocab_size,
        "records_evaluated": total,
        "languages": languages,
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--tokenizer", required=True)
    parser.add_argument("--input-jsonl", required=True)
    parser.add_argument("--text-key", default="text")
    parser.add_argument("--language-key", default="language")
    parser.add_argument("--max-records", type=int)
    parser.add_argument("--output")
    args = parser.parse_args()
    report = evaluate(args.tokenizer, args.input_jsonl, args.text_key,
                      args.language_key, args.max_records)
    rendered = json.dumps(report, indent=2, ensure_ascii=False)
    print(rendered)
    if args.output:
        Path(args.output).parent.mkdir(parents=True, exist_ok=True)
        Path(args.output).write_text(rendered + "\n", encoding="utf-8")


if __name__ == "__main__":
    main()