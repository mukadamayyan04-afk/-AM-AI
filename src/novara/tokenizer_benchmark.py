"""Benchmark a frozen NOVARA tokenizer on a UTF-8 text file."""
import argparse
import json
import time
from pathlib import Path
from .tokenizer import NovaraTokenizer


def benchmark(tokenizer_path: str, input_path: str, repeats: int = 3) -> dict:
    tokenizer = NovaraTokenizer(tokenizer_path)
    text = Path(input_path).read_text(encoding="utf-8")
    expected = tokenizer.encode(text)
    started = time.perf_counter()
    total_tokens = 0
    for _ in range(repeats):
        ids = tokenizer.encode(text)
        total_tokens += len(ids)
        decoded = tokenizer.decode(ids)
        if decoded != text:
            raise ValueError("Tokenizer round-trip mismatch; benchmark aborted")
    elapsed = time.perf_counter() - started
    return {
        "tokenizer": str(tokenizer_path),
        "vocab_size": tokenizer.vocab_size,
        "input_chars": len(text),
        "input_utf8_bytes": len(text.encode("utf-8")),
        "tokens_per_pass": len(expected),
        "repeats": repeats,
        "elapsed_seconds": round(elapsed, 6),
        "tokens_per_second": round(total_tokens / elapsed, 2) if elapsed else None,
        "chars_per_second": round((len(text) * repeats) / elapsed, 2) if elapsed else None,
        "round_trip": "PASS",
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--tokenizer", required=True)
    parser.add_argument("--input", required=True)
    parser.add_argument("--repeats", type=int, default=3)
    args = parser.parse_args()
    if args.repeats < 1:
        parser.error("--repeats must be >= 1")
    print(json.dumps(benchmark(args.tokenizer, args.input, args.repeats), indent=2))


if __name__ == "__main__":
    main()