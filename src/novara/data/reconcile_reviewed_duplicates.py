# src/novara/data/reconcile_reviewed_duplicates.py

"""Apply explicitly reviewed within-split duplicate-variant decisions."""
from __future__ import annotations

import argparse
import hashlib
import json
import unicodedata
from pathlib import Path


def digest(text: str) -> str:
    return hashlib.sha256(text.encode("utf-8")).hexdigest()


def compact(text: str) -> str:
    text = unicodedata.normalize("NFC", text).casefold()
    if text.lower().startswith("home >"):
        text = text[6:]
    text = "".join(
        " " if unicodedata.category(char).startswith("P") else char
        for char in text
    )
    return " ".join(text.split())


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--input", required=True)
    parser.add_argument("--decisions", required=True)
    parser.add_argument("--output", required=True)
    args = parser.parse_args()

    decisions = json.loads(Path(args.decisions).read_text(encoding="utf-8"))
    rows = []
    by_hash = {}
    for line_number, line in enumerate(Path(args.input).read_text(encoding="utf-8").splitlines(), 1):
        if not line.strip():
            continue
        row = json.loads(line)
        text = row.get("text")
        if not isinstance(text, str):
            raise ValueError(f"Invalid text field at input line {line_number}")
        row_hash = digest(text)
        rows.append((row_hash, line))
        by_hash[row_hash] = text

    drops = set()
    keeps = set()
    for decision in decisions["decisions"]:
        keep_hash = decision["keep_sha256"]
        drop_hash = decision["drop_sha256"]
        if keep_hash not in by_hash or drop_hash not in by_hash:
            raise ValueError(f"Candidate {decision['candidate_id']} hash missing from input")
        if compact(by_hash[keep_hash]) != compact(by_hash[drop_hash]):
            raise ValueError(f"Candidate {decision['candidate_id']} is not text-equivalent")
        if drop_hash in drops or keep_hash in drops:
            raise ValueError("Conflicting duplicate decisions")
        drops.add(drop_hash)
        keeps.add(keep_hash)

    output = Path(args.output)
    output.parent.mkdir(parents=True, exist_ok=True)
    with output.open("w", encoding="utf-8") as handle:
        for row_hash, line in rows:
            if row_hash not in drops:
                handle.write(line + "\n")

    result = {
        "input": str(args.input),
        "output": str(output),
        "input_records": len(rows),
        "dropped_records": len(drops),
        "output_records": len(rows) - len(drops),
        "keep_hashes_verified": len(keeps),
        "drop_hashes_verified": len(drops),
        "output_sha256": hashlib.sha256(output.read_bytes()).hexdigest(),
        "decisions_file": args.decisions,
    }
    print(json.dumps(result, indent=2))
    Path(str(output) + ".manifest.json").write_text(
        json.dumps(result, indent=2) + "\n", encoding="utf-8"
    )


if __name__ == "__main__":
    main()