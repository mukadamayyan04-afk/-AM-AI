"""Train, validate, and freeze an AM NOVARA native tokenizer."""
import argparse
import hashlib
import json
from pathlib import Path

from .tokenizer import train_tokenizer, NovaraTokenizer


def sha256_path(path: str | Path) -> str:
    path = Path(path)
    digest = hashlib.sha256()
    files = [path] if path.is_file() else sorted(p for p in path.rglob("*") if p.is_file())
    for item in files:
        with item.open("rb") as handle:
            for chunk in iter(lambda: handle.read(1024 * 1024), b""):
                digest.update(chunk)
    return digest.hexdigest()


def path_bytes(path: Path) -> int:
    if path.is_file():
        return path.stat().st_size
    return sum(item.stat().st_size for item in path.rglob("*") if item.is_file())


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--input", nargs="+", required=True)
    parser.add_argument("--output", required=True)
    parser.add_argument("--vocab-size", type=int, default=32000)
    parser.add_argument("--min-frequency", type=int, default=2)
    parser.add_argument("--require-exact-vocab", action="store_true")
    parser.add_argument("--fields", default=None,
                        help="Comma-separated JSON/CSV fields; defaults to NOVARA multilingual and code fields.")
    parser.add_argument("--source-manifest", action="append", default=[])
    parser.add_argument("--model-config", default=None,
                        help="Optional NOVARA model config; its vocab_size must match the tokenizer.")
    args = parser.parse_args()

    fields = [item.strip() for item in args.fields.split(",") if item.strip()] if args.fields else None
    training_report = train_tokenizer(args.input, args.output, args.vocab_size, args.min_frequency,
                                       **({"field_keys": fields} if fields else {}))
    tokenizer = NovaraTokenizer(args.output)
    inputs = []
    for item in args.input:
        path = Path(item)
        if not path.exists():
            raise FileNotFoundError(path)
        inputs.append({"path": str(path), "bytes": path_bytes(path), "sha256": sha256_path(path)})
    source_manifests = []
    model_config = None
    if args.model_config:
        model_config = json.loads(Path(args.model_config).read_text(encoding="utf-8"))
        expected_vocab = int(model_config["vocab_size"])
        if tokenizer.vocab_size != expected_vocab:
            raise SystemExit(f"Tokenizer vocab {tokenizer.vocab_size} does not match model config vocab_size {expected_vocab}.")
    for item in args.source_manifest:
        path = Path(item)
        if not path.is_file():
            raise FileNotFoundError(path)
        source_manifests.append({"path": str(path), "sha256": sha256_path(path)})

    report = {
        "schema_version": 3,
        "format": "novara-byte-bpe-v2",
        "tokenizer": str(Path(args.output)),
        "tokenizer_sha256": sha256_path(args.output),
        "requested_vocab_size": args.vocab_size,
        "actual_vocab_size": tokenizer.vocab_size,
        "exact_vocab_match": tokenizer.vocab_size == args.vocab_size,
        "min_frequency": args.min_frequency,
        "special_tokens": {
            "pad": tokenizer.pad_id, "unk": tokenizer.unknown_id,
            "bos": tokenizer.bos_id, "eos": tokenizer.eos_id,
            "sep": tokenizer.sep_id, "user": tokenizer.user_id,
            "assistant": tokenizer.assistant_id,
        },
        "inputs": inputs,
        "source_manifests": source_manifests,
        "fields": fields or "NOVARA multilingual and code defaults",
        "training_records": training_report.get("training_records"),
        "field_record_counts": training_report.get("field_record_counts", {}),
        "unicode_script_character_counts": training_report.get("unicode_script_character_counts", {}),
        "pretokenization": training_report.get("pretokenization"),
        "normalization": training_report.get("normalization"),
        "model_config": args.model_config,
    }
    if args.require_exact_vocab and tokenizer.vocab_size != args.vocab_size:
        raise SystemExit(
            f"Tokenizer reached {tokenizer.vocab_size:,}, not required "
            f"{args.vocab_size:,}. Add diverse approved corpus text; not frozen."
        )
    Path(args.output + ".manifest.json").write_text(
        json.dumps(report, indent=2, ensure_ascii=False) + "\n", encoding="utf-8"
    )
    print(json.dumps(report, indent=2, ensure_ascii=False))


if __name__ == "__main__":
    main()