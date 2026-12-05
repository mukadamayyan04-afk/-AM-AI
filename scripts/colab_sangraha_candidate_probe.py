#!/usr/bin/env python3
"""Bounded, non-training probe of Sangraha Verified.

This deliberately preserves raw source fields and provenance. It does NOT create
NOVARA train/validation JSONL, approve rights, or tokenize data.
Run in Colab after reviewing the dataset terms and the project gate.
"""
from __future__ import annotations

import argparse
import hashlib
import json
from pathlib import Path

from datasets import load_dataset

DEFAULT_REVISION = "8b813c3f62d37b2fa174d68c31e8b35ae2fe85e8"
LANGUAGES = ("hin", "mar", "eng")


def sha256(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as handle:
        for block in iter(lambda: handle.read(1024 * 1024), b""):
            digest.update(block)
    return digest.hexdigest()


def probe(language: str, limit: int, revision: str, output: Path) -> dict:
    stream = load_dataset(
        "ai4bharat/sangraha",
        data_dir=f"verified/{language}",
        split="train",
        streaming=True,
        revision=revision,
    )
    output.parent.mkdir(parents=True, exist_ok=True)
    count = 0
    first_keys: list[str] = []
    with output.open("w", encoding="utf-8") as handle:
        for row in stream:
            if not isinstance(row, dict):
                continue
            if not first_keys:
                first_keys = sorted(str(key) for key in row.keys())
            envelope = {
                "source_id": "ai4bharat-sangraha-verified-candidate",
                "source_revision": revision,
                "component": "verified",
                "language_partition": language,
                "record_index_in_stream": count,
                "raw_row": row,
            }
            handle.write(json.dumps(envelope, ensure_ascii=False, default=str) + "\n")
            count += 1
            if count >= limit:
                break
    return {
        "language_partition": language,
        "records_written": count,
        "first_record_fields": first_keys,
        "output": str(output),
        "output_sha256": sha256(output),
        "status": "sampled_for_manual_provenance_review_only",
    }


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--revision", default=DEFAULT_REVISION)
    parser.add_argument("--per-language", type=int, default=1000)
    parser.add_argument("--languages", nargs="+", default=list(LANGUAGES))
    parser.add_argument("--output-dir", default="data/candidate_samples/sangraha_verified")
    args = parser.parse_args()
    if args.per_language < 1 or args.per_language > 5000:
        raise SystemExit("--per-language must be between 1 and 5000")
    reports = []
    for language in args.languages:
        path = Path(args.output_dir) / f"{language}.raw.jsonl"
        reports.append(probe(language, args.per_language, args.revision, path))
    report = {
        "schema_version": 1,
        "source_id": "ai4bharat-sangraha-verified-candidate",
        "source_revision": args.revision,
        "component": "verified",
        "purpose": "bounded source-schema/provenance inspection only",
        "training_approved": False,
        "rights_approved": False,
        "languages": reports,
    }
    report_path = Path(args.output_dir) / "probe_report.json"
    report_path.write_text(json.dumps(report, indent=2, ensure_ascii=False), encoding="utf-8")
    print(json.dumps(report, indent=2, ensure_ascii=False))


if __name__ == "__main__":
    main()
