"""Normalize, filter, deduplicate and group-split text records."""
import argparse, csv, hashlib, json, re, sqlite3, unicodedata
from pathlib import Path
from typing import Iterator

TAG_RE = re.compile(r"<[^>]{1,200}>")

def clean_text(value: str) -> str:
    text = unicodedata.normalize("NFC", value).replace("\r\n", "\n").replace("\r", "\n")
    text = TAG_RE.sub(" ", text)
    text = "".join(ch if ch in "\n\t" or unicodedata.category(ch)[0] != "C" else " " for ch in text)
    text = re.sub(r"[\t\f\v ]+", " ", text)
    text = re.sub(r" *\n *", "\n", text)
    return re.sub(r"\n{3,}", "\n\n", text).strip()

def is_contentful(text: str, min_alnum: int = 10, min_ratio: float = 0.20) -> bool:
    """Reject separator/noise-only rows without requiring Latin characters."""
    if not text:
        return False
    alnum = sum(ch.isalnum() for ch in text)
    return alnum >= min_alnum and alnum / max(1, len(text)) >= min_ratio

def split_long(text: str, limit: int) -> list[str]:
    if len(text) <= limit: return [text]
    parts = []
    paragraphs = [p.strip() for p in re.split(r"\n\s*\n", text) if p.strip()]
    if len(paragraphs) <= 1: paragraphs = re.split(r"(?<=[.!?।])\s+", text)
    for para in paragraphs:
        while len(para) > limit:
            cut = para.rfind(" ", 0, limit + 1)
            if cut < limit // 2: cut = limit
            parts.append(para[:cut].strip())
            para = para[cut:].strip()
        if para: parts.append(para)
    return [p for p in parts if p]

def records(path: Path) -> Iterator[dict]:
    suffix = path.suffix.lower()
    if suffix in {".txt", ".text"}:
        with path.open(encoding="utf-8", errors="replace") as f:
            for line in f: yield {"text": line}
    elif suffix in {".jsonl", ".ndjson"}:
        with path.open(encoding="utf-8", errors="replace") as f:
            for line in f:
                if line.strip():
                    item = json.loads(line)
                    nested = item.get("row") if isinstance(item, dict) else None
                    if isinstance(nested, dict):
                        yield {**nested, "_intake_source_id": item.get("source_id"),
                               "_intake_license": item.get("license"),
                               "_intake_revision": item.get("revision"),
                               "_intake_dataset": item.get("dataset"),
                               "_intake_config": item.get("config"),
                               "_intake_split": item.get("split")}
                    else: yield item
    elif suffix in {".tsv", ".csv"}:
        with path.open(encoding="utf-8", errors="replace", newline="") as f:
            yield from csv.DictReader(f, delimiter="\t" if suffix == ".tsv" else ",")
    else: raise ValueError(f"Unsupported input format: {suffix}")

def prepare_dataset(input_path, output_dir, text_columns=None, lang_column=None,
                    source_id="unspecified", license_name="UNVERIFIED", min_chars=20,
                    max_chars=20000, validation_percent=2):
    source, out = Path(input_path), Path(output_dir)
    out.mkdir(parents=True, exist_ok=True)
    columns = text_columns or ["text"]
    if not 0 <= validation_percent < 50: raise ValueError("validation_percent must be in [0, 50)")
    counts = {"seen": 0, "kept": 0, "duplicates": 0, "too_short": 0, "low_quality": 0,
              "long_docs_split": 0, "train_records": 0, "validation_records": 0}
    languages, revisions, datasets, configs, source_splits = {}, set(), set(), set(), set()
    train_path, val_path = out / "train.jsonl", out / "validation.jsonl"
    db_path = out / ".dedupe.sqlite3"
    with sqlite3.connect(db_path) as db, train_path.open("w", encoding="utf-8") as train_f, val_path.open("w", encoding="utf-8") as val_f:
        db.execute("CREATE TABLE IF NOT EXISTS seen (digest TEXT PRIMARY KEY)")
        for record in records(source):
            counts["seen"] += 1
            if record.get("_intake_revision"): revisions.add(record["_intake_revision"])
            if record.get("_intake_dataset"): datasets.add(record["_intake_dataset"])
            if record.get("_intake_config"): configs.add(record["_intake_config"])
            if record.get("_intake_split"): source_splits.add(record["_intake_split"])
            plain = source.suffix.lower() in {".txt", ".text"}
            pairs = [("und", record.get("text", ""))] if plain else [
                (str(record.get(lang_column, col)) if lang_column else col, record.get(col, "")) for col in columns
            ]
            cleaned_pairs = [(lang, clean_text(value)) for lang, value in pairs if isinstance(value, str)]
            group_material = "\n".join(f"{lang}\0{value}" for lang, value in cleaned_pairs if value)
            group_digest = hashlib.sha256(group_material.encode("utf-8")).hexdigest()
            is_validation = int(group_digest[:8], 16) % 100 < validation_percent
            for language, text in cleaned_pairs:
                if len(text) < min_chars:
                    counts["too_short"] += 1
                    continue
                if not is_contentful(text):
                    counts["low_quality"] += 1
                    continue
                chunks = split_long(text, max_chars)
                if len(chunks) > 1: counts["long_docs_split"] += 1
                for chunk in chunks:
                    if len(chunk) < min_chars:
                        counts["too_short"] += 1
                        continue
                    if not is_contentful(chunk):
                        counts["low_quality"] += 1
                        continue
                    digest = hashlib.sha256(chunk.encode("utf-8")).hexdigest()
                    inserted = db.execute("INSERT OR IGNORE INTO seen(digest) VALUES (?)", (digest,)).rowcount
                    if not inserted:
                        counts["duplicates"] += 1
                        continue
                    row = {"text": chunk, "language": language, "source_id": source_id,
                           "license": license_name, "sha256": digest, "group_sha256": group_digest}
                    target = val_f if is_validation else train_f
                    target.write(json.dumps(row, ensure_ascii=False) + "\n")
                    counts["kept"] += 1
                    key = "validation_records" if is_validation else "train_records"
                    counts[key] += 1
                    languages[language] = languages.get(language, 0) + 1
        db.commit()
    db_path.unlink(missing_ok=True)
    from novara.data.audit import sha256_file
    manifest = {"schema_version": 3, "source_file": source.name, "source_id": source_id,
        "source_sha256": sha256_file(source), "license": license_name,
        "dataset_ids": sorted(datasets), "dataset_revisions": sorted(revisions),
        "dataset_configs": sorted(configs), "dataset_splits": sorted(source_splits),
        "split_method": f"group_sha256_bucket_{validation_percent}_percent_validation",
        "deduplication": "exact_sha256_global_across_splits_sqlite",
        "counts": counts, "language_record_counts": languages,
        "outputs": {"train": {"path": train_path.name, "sha256": sha256_file(train_path)},
                    "validation": {"path": val_path.name, "sha256": sha256_file(val_path)}}}
    (out / "dataset_manifest.json").write_text(json.dumps(manifest, indent=2, ensure_ascii=False), encoding="utf-8")
    return manifest

def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--input", required=True); p.add_argument("--output-dir", default="data/processed")
    p.add_argument("--text-columns", nargs="+", default=["text"]); p.add_argument("--lang-column")
    p.add_argument("--source-id", default="unspecified"); p.add_argument("--license", dest="license_name", default="UNVERIFIED")
    p.add_argument("--min-chars", type=int, default=20); p.add_argument("--max-chars", type=int, default=20000)
    p.add_argument("--validation-percent", type=int, default=2); a = p.parse_args()
    result = prepare_dataset(a.input, a.output_dir, a.text_columns, a.lang_column,
        a.source_id, a.license_name, a.min_chars, a.max_chars, a.validation_percent)
    print(json.dumps(result, indent=2, ensure_ascii=False))
if __name__ == "__main__": main()