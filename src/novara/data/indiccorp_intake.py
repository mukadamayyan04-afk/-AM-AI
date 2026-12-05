"""Revision-pinned, bounded IndicCorp v2 intake and quality audit.

Downloads deterministic byte ranges from an immutable Hugging Face revision.
The full corpus is never downloaded by this tool.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import re
import urllib.request
from pathlib import Path

from novara.data.prepare import clean_text, prepare_dataset

DATASET = "ai4bharat/IndicCorpV2"
REVISION = "2d7285e6ce14fdb3fb2449c9f89427b9f582ac3f"
LICENSE = "CC0-1.0 (declared by dataset publisher)"
LANGUAGES = {
    "as": ("data/as.txt", "Assamese", "Bengali"),
    "bn": ("data/bn.txt", "Bengali", "Bengali"),
    "gu": ("data/gu.txt", "Gujarati", "Gujarati"),
    "hi": ("data/hi-1.txt", "Hindi", "Devanagari"),
    "kn": ("data/kn.txt", "Kannada", "Kannada"),
    "ml": ("data/ml.txt", "Malayalam", "Malayalam"),
    "mr": ("data/mr.txt", "Marathi", "Devanagari"),
    "pa": ("data/pa.txt", "Punjabi", "Gurmukhi"),
    "ta": ("data/ta.txt", "Tamil", "Tamil"),
    "te": ("data/te.txt", "Telugu", "Telugu"),
    "ur": ("data/ur.txt", "Urdu", "Arabic"),
}
FILE_SIZES = {
    "data/as.txt": 1182787233, "data/bn.txt": 15992871652,
    "data/gu.txt": 14130326225, "data/hi-1.txt": 26661096882,
    "data/kn.txt": 19582655935, "data/ml.txt": 26319980640,
    "data/mr.txt": 14553660884, "data/pa.txt": 9480517356,
    "data/ta.txt": 11790368869, "data/te.txt": 15760603733,
    "data/ur.txt": 5589070760,
}
EMAIL_RE = re.compile(r"(?i)\b[A-Z0-9._%+-]+@[A-Z0-9.-]+\.[A-Z]{2,}\b")
URL_RE = re.compile(r"(?i)\b(?:https?://|www\.)\S+")
PHONE_RE = re.compile(r"(?<!\w)(?:\+?\d[\d .()/-]{7,}\d)(?!\w)")


def _get_range(path: str, start: int, size: int) -> bytes:
    url = f"https://huggingface.co/datasets/{DATASET}/resolve/{REVISION}/{path}"
    request = urllib.request.Request(url, headers={"Range": f"bytes={start}-{start + size - 1}"})
    with urllib.request.urlopen(request, timeout=90) as response:
        status = getattr(response, "status", 200)
        data = response.read()
        if status != 206:
            raise RuntimeError(f"Expected HTTP 206 for {path} at {start}; received {status}")
        content_range = response.headers.get("Content-Range", "")
        if not content_range.startswith(f"bytes {start}-"):
            raise RuntimeError(f"Unexpected Content-Range for {path}: {content_range}")
        return data


def _script_ratio(text: str, expected: str) -> float:
    letters = [ch for ch in text if ch.isalpha()]
    if not letters:
        return 0.0
    matches = 0
    for ch in letters:
        try:
            if expected.upper() in __import__("unicodedata").name(ch, ""):
                matches += 1
        except Exception:
            pass
    return matches / len(letters)


def acquire(output_jsonl: str | Path, manifest_path: str | Path,
            bytes_per_range: int = 2 * 1024 * 1024, ranges_per_language: int = 3,
            min_chars: int = 40) -> dict:
    output_jsonl, manifest_path = Path(output_jsonl), Path(manifest_path)
    output_jsonl.parent.mkdir(parents=True, exist_ok=True)
    manifest_path.parent.mkdir(parents=True, exist_ok=True)
    stats = {}
    seen = set()
    all_records = []
    for code, (source_file, language, expected_script) in LANGUAGES.items():
        total_size = FILE_SIZES[source_file]
        if ranges_per_language < 1 or bytes_per_range < 65536:
            raise ValueError("Use at least one range of 64 KiB or larger")
        offsets = [int((total_size - bytes_per_range) * i / max(1, ranges_per_language - 1))
                   for i in range(ranges_per_language)]
        language_stats = {"file": source_file, "source_file_bytes": total_size,
                          "ranges": [], "lines_seen": 0, "kept": 0, "duplicates": 0,
                          "too_short": 0, "script_mismatch": 0, "redactions": 0}
        for offset in offsets:
            size = min(bytes_per_range, total_size - offset)
            blob = _get_range(source_file, offset, size)
            language_stats["ranges"].append({"offset": offset, "bytes": len(blob),
                                              "sha256": hashlib.sha256(blob).hexdigest()})
            if offset:
                first_newline = blob.find(b"\n")
                if first_newline < 0:
                    continue
                blob = blob[first_newline + 1:]
            lines = blob.splitlines()
            # The final line is omitted for non-EOF ranges because it may be truncated.
            if offset + size < total_size and lines:
                lines = lines[:-1]
            for raw in lines:
                language_stats["lines_seen"] += 1
                decoded = raw.decode("utf-8", errors="replace")
                if decoded.count("\ufffd") / max(1, len(decoded)) > 0.002:
                    continue
                text = clean_text(decoded)
                if len(text) < min_chars:
                    language_stats["too_short"] += 1
                    continue
                ratio = _script_ratio(text, expected_script)
                if ratio < 0.25:
                    language_stats["script_mismatch"] += 1
                    continue
                redacted = EMAIL_RE.sub("[EMAIL]", text)
                redacted = URL_RE.sub("[URL]", redacted)
                redacted = PHONE_RE.sub("[PHONE]", redacted)
                if redacted != text:
                    language_stats["redactions"] += 1
                text = redacted
                digest = hashlib.sha256(text.encode("utf-8")).hexdigest()
                if digest in seen:
                    language_stats["duplicates"] += 1
                    continue
                seen.add(digest)
                all_records.append({
                    "source_id": DATASET, "license": LICENSE, "revision": REVISION,
                    "dataset": DATASET, "row": {"text": text, "language": code},
                    "source_file": source_file, "sample_offset_group": offset,
                    "text_sha256": digest,
                })
                language_stats["kept"] += 1
        stats[code] = language_stats
    with output_jsonl.open("w", encoding="utf-8") as handle:
        for record in all_records:
            handle.write(json.dumps(record, ensure_ascii=False) + "\n")
    audit = {
        "schema_version": 1, "dataset": DATASET, "revision": REVISION,
        "license_declaration": LICENSE,
        "license_caveat": "Publisher declares CC0-1.0; retain source attribution/provenance and review source-level rights where applicable.",
        "sampling": {"method": "deterministic evenly spaced HTTP byte ranges per language file",
                     "bytes_per_range": bytes_per_range, "ranges_per_language": ranges_per_language,
                     "full_dataset_downloaded": False},
        "languages": stats,
        "total_records": len(all_records),
        "total_kept_bytes_utf8": sum(len(r["row"]["text"].encode("utf-8")) for r in all_records),
        "output": str(output_jsonl),
    }
    manifest_path.write_text(json.dumps(audit, indent=2, ensure_ascii=False), encoding="utf-8")
    return audit


def prepare(input_jsonl: str | Path, output_dir: str | Path) -> dict:
    return prepare_dataset(input_jsonl, output_dir, text_columns=["text"],
                           lang_column="language", source_id=DATASET,
                           license_name=LICENSE, min_chars=40,
                           validation_percent=2)


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", default="data/raw/indiccorp_v2_sample.jsonl")
    parser.add_argument("--manifest", default="data/processed/indiccorp_v2_sample/stage11_audit.json")
    parser.add_argument("--output-dir", default="data/processed/indiccorp_v2_sample")
    parser.add_argument("--bytes-per-range", type=int, default=2 * 1024 * 1024)
    parser.add_argument("--ranges-per-language", type=int, default=3)
    args = parser.parse_args()
    audit = acquire(args.output, args.manifest, args.bytes_per_range, args.ranges_per_language)
    prepared = prepare(args.output, args.output_dir)
    print(json.dumps({"audit": audit, "prepared": prepared}, indent=2, ensure_ascii=False))


if __name__ == "__main__":
    main()