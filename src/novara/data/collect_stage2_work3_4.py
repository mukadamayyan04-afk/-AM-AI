# src/novara/data/collect_stage2_work3_4.py

"""Collect bounded, provenance-preserving English, Roman Hinglish and Python code candidates.

Raw outputs are intentionally ignored by git. This script never marks candidates as legally
cleared; it records upstream license/provenance caveats for later source-level review.
"""
from __future__ import annotations

import ast
import csv
import hashlib
import json
import re
import time
from pathlib import Path
from urllib.parse import urlencode
from urllib.request import Request, urlopen

ROOT = Path(__file__).resolve().parents[3]
OUT = ROOT / "data" / "raw" / "stage2_work3_4"
ALLOW_CODE_LICENSES = {"mit", "apache-2.0", "bsd-2-clause", "bsd-3-clause", "isc", "unlicense", "cc0-1.0"}
EXPECTED = {
    "LingoIITGN/HinGE": "e25a10382d9adb77f3a4f03b721fbd0a43c0de4c",
    "LingoIITGN/PHINC": "44b5471df75e508b9d6fcdbcc93df04bb1e84056",
    "razhan/code-valid": "13d6991eab2b0ea535775b133d2565b8c3f31fc7",
}
BOOK_IDS = [11, 1342, 84, 1661]


def request_bytes(url: str, timeout: int = 25) -> bytes:
    req = Request(url, headers={"User-Agent": "AM-NOVARA-dataset-intake/1.0"})
    with urlopen(req, timeout=timeout) as response:
        return response.read()


def get_json(url: str, timeout: int = 25):
    return json.loads(request_bytes(url, timeout).decode("utf-8"))


def sha256(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def clean_social_text(value: str) -> str:
    text = value.replace("\r\n", "\n").replace("\r", "\n")
    text = re.sub("https?://[^ ]*", "[URL]", text)
    text = re.sub("[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+[.][A-Za-z]{2,}", "[EMAIL]", text)
    text = re.sub("@[A-Za-z0-9_.-]+", "@USER", text)
    text = re.sub("[0-9]{7,}", "[NUMBER]", text)
    text = re.sub(r"[ \t]+", " ", text)
    return text.strip()


def write_jsonl(path: Path, rows: list[dict]) -> str:
    path.parent.mkdir(parents=True, exist_ok=True)
    payload = "".join(json.dumps(row, ensure_ascii=False, sort_keys=True) + "\n" for row in rows).encode("utf-8")
    path.write_bytes(payload)
    return sha256(payload)


def collect_gutenberg() -> dict:
    rows, rejected = [], []
    for book_id in BOOK_IDS:
        try:
            book = get_json(f"https://gutendex.com/books/{book_id}", timeout=6)
            if book.get("copyright") is not False or "en" not in book.get("languages", []):
                rejected.append({"id": book_id, "reason": "not confirmed English + US public-domain by Gutendex"})
                continue
            formats = book.get("formats", {})
            text_urls = [(mime, url) for mime, url in formats.items()
                         if mime.startswith("text/plain") and url.startswith("https://")]
            if not text_urls:
                rejected.append({"id": book_id, "reason": "no plain-text format"})
                continue
            _, text_url = sorted(text_urls, key=lambda x: ("utf-8" not in x[0].lower(), len(x[1])))[0]
            raw = request_bytes(text_url, timeout=20)
            text = raw.decode("utf-8-sig", errors="replace")
            start = re.search(r"\*\*\* START OF (?:THE|THIS) PROJECT GUTENBERG EBOOK[^\n]*\*\*\*", text, re.I)
            end = re.search(r"\*\*\* END OF (?:THE|THIS) PROJECT GUTENBERG EBOOK[^\n]*\*\*\*", text, re.I)
            if start:
                text = text[start.end():]
            if end:
                text = text[:end.start()]
            text = re.sub(r"\n{3,}", "\n\n", text).strip()
            if len(text) < 2000:
                rejected.append({"id": book_id, "reason": "text too short after boilerplate removal"})
                continue
            rows.append({
                "text": text,
                "language": "en",
                "source_id": "project-gutenberg-individual-book",
                "source_record_id": str(book_id),
                "title": book.get("title", ""),
                "authors": book.get("authors", []),
                "copyright": False,
                "rights_scope": "Gutendex marks public-domain status for the United States only; jurisdiction-specific review remains required",
                "license": "Public Domain (US status reported by Gutendex; not a global legal opinion)",
                "source_url": f"https://www.gutenberg.org/ebooks/{book_id}",
                "text_url": text_url,
                "text_sha256": sha256(text.encode("utf-8")),
                "attribution": "Project Gutenberg; individual work metadata retained",
            })
            time.sleep(0.15)
        except Exception as exc:
            rejected.append({"id": book_id, "reason": f"fetch/verification error: {type(exc).__name__}: {exc}"})
    output = OUT / "english_gutenberg.jsonl"
    digest = write_jsonl(output, rows)
    return {"source_id": "project-gutenberg-individual-book", "records": len(rows),
            "rejected": rejected, "output": str(output.relative_to(ROOT)), "sha256": digest,
            "rights_status": "candidate_only_us_public_domain_flag_per_work; not cleared for India or other jurisdictions"}


def download_pinned_csv(dataset: str, revision: str, filename: str) -> tuple[list[dict], str, int]:
    url = f"https://huggingface.co/datasets/{dataset}/resolve/{revision}/{filename}"
    payload = request_bytes(url, timeout=45)
    text = payload.decode("utf-8-sig", errors="replace")
    records = list(csv.DictReader(text.splitlines()))
    return records, sha256(payload), len(payload)


def parse_list(value: str) -> list[str]:
    if not value:
        return []
    try:
        parsed = ast.literal_eval(value)
        if isinstance(parsed, list):
            return [str(x) for x in parsed if isinstance(x, str)]
    except (ValueError, SyntaxError):
        pass
    return [value]


def collect_gutenberg_commonpile(limit: int = 100) -> dict:
    dataset = "common-pile/project_gutenberg"
    expected_revision = "01dc90a5002f8977c7fb03a372c14bca29c65cf1"
    before = get_json(f"https://huggingface.co/api/datasets/{dataset}").get("sha")
    if before != expected_revision:
        raise RuntimeError(f"{dataset} head changed: expected {expected_revision}, got {before}")
    rows, offset = [], 0
    while len(rows) < limit:
        length = min(20, limit - len(rows))
        params = urlencode({"dataset": dataset, "config": "default", "split": "train", "offset": offset, "length": length})
        page = get_json("https://datasets-server.huggingface.co/rows?" + params, timeout=30).get("rows", [])
        if not page:
            break
        rows.extend(page)
        offset += len(page)
        if len(page) < length:
            break
    after = get_json(f"https://huggingface.co/api/datasets/{dataset}").get("sha")
    if after != before:
        raise RuntimeError(f"{dataset} head changed during sampling: {before} -> {after}")
    candidates, seen = [], set()
    for wrapped in rows:
        item = wrapped.get("row", {})
        meta = item.get("metadata") or {}
        text = item.get("text", "")
        if meta.get("language") != "en" or meta.get("license") != "Public Domain":
            continue
        if not isinstance(text, str) or len(text) < 2000 or len(text) > 500000:
            continue
        record_id = str(item.get("id", ""))
        if record_id in seen:
            continue
        seen.add(record_id)
        candidates.append({
            "text": text, "language": "en", "source_id": "common-pile-project-gutenberg-candidate",
            "source_record_id": record_id, "title": meta.get("title", ""),
            "license": meta.get("license", "UNVERIFIED"), "source_url": meta.get("url", ""),
            "source_revision": before, "dataset_source": "Common Pile Project Gutenberg",
            "rights_status": "quarantined_candidate; Common Pile warns per-record license metadata may be inaccurate; verify individual Gutenberg record before training",
            "attribution": "Project Gutenberg and Common Pile; retain individual work metadata and dataset citation",
        })
    output = OUT / "english_commonpile_gutenberg_candidates.jsonl"
    digest = write_jsonl(output, candidates)
    return {"source_id": "common-pile-project-gutenberg-candidate", "revision_head_checked": before,
            "rows_scanned": len(rows), "english_public_domain_candidates": len(candidates),
            "output": str(output.relative_to(ROOT)), "sha256": digest,
            "rights_status": "quarantined; metadata is not legal clearance and each work requires record-level verification"}


def collect_hinge() -> dict:
    dataset, revision = "LingoIITGN/HinGE", EXPECTED["LingoIITGN/HinGE"]
    raw, file_hash, byte_count = download_pinned_csv(dataset, revision, "HinGE.csv")
    rows, seen = [], set()
    for idx, item in enumerate(raw):
        variants = parse_list(item.get("Human-generated Hinglish", ""))
        for variant_idx, variant in enumerate(variants):
            text = clean_social_text(variant)
            if len(text) < 18:
                continue
            digest = sha256(text.encode("utf-8"))
            if digest in seen:
                continue
            seen.add(digest)
            rows.append({
                "text": text, "language": "roman_hinglish",
                "source_id": "lingoiitgn-hinge-human-generated",
                "source_record_id": str(idx), "variant_index": variant_idx,
                "license": "CC-BY-4.0 declared by dataset card",
                "attribution": "Lingo Research Group, IIT Gandhinagar; cite HinGE (Srivastava & Singh, 2021)",
                "source_revision": revision,
                "rights_status": "candidate_only; underlying IITB parallel-source terms require separate confirmation",
                "source_url": f"https://huggingface.co/datasets/{dataset}/tree/{revision}",
            })
    output = OUT / "hinge_human_hinglish.jsonl"
    digest = write_jsonl(output, rows)
    return {"source_id": "lingoiitgn-hinge-human-generated", "revision": revision,
            "source_file_sha256": file_hash, "source_file_bytes": byte_count,
            "source_rows": len(raw), "human_hinglish_records": len(rows),
            "output": str(output.relative_to(ROOT)), "sha256": digest,
            "rights_status": "candidate_only; human-generated field selected; source-corpus rights still need confirmation"}


def collect_phinc() -> dict:
    dataset, revision = "LingoIITGN/PHINC", EXPECTED["LingoIITGN/PHINC"]
    raw, file_hash, byte_count = download_pinned_csv(dataset, revision, "PHINC.csv")
    rows, seen, rejected = [], set(), 0
    for idx, item in enumerate(raw):
        hinglish = clean_social_text(item.get("Sentence", ""))
        english = clean_social_text(item.get("English_Translation", ""))
        if len(hinglish) < 12:
            rejected += 1
            continue
        digest = sha256(hinglish.encode("utf-8"))
        if digest in seen:
            continue
        seen.add(digest)
        rows.append({
            "text": hinglish, "language": "roman_hinglish",
            "english_translation": english,
            "source_id": "lingoiitgn-phinc",
            "source_record_id": str(idx),
            "license": "CC-BY-4.0 declared by dataset card",
            "attribution": "Lingo Research Group, IIT Gandhinagar; cite PHINC (Srivastava & Singh, 2020)",
            "source_revision": revision,
            "rights_status": "candidate_only; original social-media source rights and privacy review required",
            "source_url": f"https://huggingface.co/datasets/{dataset}/tree/{revision}",
        })
    output = OUT / "phinc_hinglish.jsonl"
    digest = write_jsonl(output, rows)
    return {"source_id": "lingoiitgn-phinc", "revision": revision,
            "source_file_sha256": file_hash, "source_file_bytes": byte_count,
            "source_rows": len(raw), "kept_hinglish_records": len(rows),
            "short_rows_rejected": rejected, "output": str(output.relative_to(ROOT)),
            "sha256": digest,
            "rights_status": "candidate_only; social-media origin, attribution and privacy review remain required"}


def collect_code_valid(max_scan: int = 3000, max_keep: int = 150) -> dict:
    dataset = "razhan/code-valid"
    expected_revision = EXPECTED[dataset]
    meta = get_json(f"https://huggingface.co/api/datasets/{dataset}")
    revision = meta.get("sha")
    if revision != expected_revision:
        raise RuntimeError(f"{dataset} head changed: expected {expected_revision}, got {revision}")
    allow = ALLOW_CODE_LICENSES
    rows, repos, seen = [], set(), set()
    offset, scanned = 0, 0
    while scanned < max_scan and len(rows) < max_keep:
        length = min(100, max_scan - scanned)
        params = urlencode({"dataset": dataset, "config": "default", "split": "train",
                            "offset": offset, "length": length})
        page = get_json("https://datasets-server.huggingface.co/rows?" + params, timeout=20).get("rows", [])
        if not page:
            break
        for wrapped in page:
            item = wrapped.get("row", {})
            repo = str(item.get("repo_name", ""))
            path = str(item.get("path", ""))
            license_name = str(item.get("license", "")).lower()
            code = item.get("content", "")
            if license_name not in allow or not isinstance(code, str):
                continue
            if str(item.get("copies", "1")) != "1" or item.get("autogenerated") is True or item.get("config_test") is True:
                continue
            lower_path = path.lower()
            if any(part in lower_path for part in ("/vendor/", "/third_party/", "/node_modules/", "/dist/", "/build/", "generated", ".min.py")):
                continue
            if len(code) < 120 or len(code) > 120000 or repo in repos:
                continue
            digest = sha256(code.encode("utf-8"))
            if digest in seen:
                continue
            seen.add(digest)
            repos.add(repo)
            rows.append({
                "text": code, "language": "python",
                "source_id": "razhan-code-valid-permissive-license-sample",
                "repo_name": repo, "path": path, "license": license_name,
                "source_record_id": f"{repo}:{path}",
                "source_url": f"https://github.com/{repo}",
                "source_revision": revision,
                "attribution": f"Original repository {repo}; preserve its license and copyright notices",
                "rights_status": "candidate_only; repository-level license label, no per-file snapshot; verify upstream license before training",
            })
            if len(rows) >= max_keep:
                break
        scanned += len(page)
        offset += len(page)
        if len(page) < length:
            break
        time.sleep(0.08)
    after = get_json(f"https://huggingface.co/api/datasets/{dataset}").get("sha")
    if after != revision:
        raise RuntimeError(f"{dataset} head changed during row sampling: {revision} -> {after}")
    output = OUT / "code_valid_python.jsonl"
    digest = write_jsonl(output, rows)
    return {"source_id": "razhan-code-valid-permissive-license-sample",
            "revision_head_checked": revision, "rows_scanned": scanned,
            "records_kept": len(rows), "unique_repositories": len(repos),
            "license_allowlist": sorted(allow), "output": str(output.relative_to(ROOT)),
            "sha256": digest,
            "revision_limitation": "datasets-server rows API has no historical revision selector; head checked before and after, therefore sample is provisional and not an immutable-revision download",
            "rights_status": "candidate_only; upstream repository license and snapshot must be verified per repository"}


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    result = {
        "schema_version": 1,
        "collection_date": "2026-12-05",
        "english_individual_work_probe": {"records": 0, "status": "direct per-book retrieval timed out in this environment; no direct-book file retained"},
        "english_commonpile_candidates": collect_gutenberg_commonpile(limit=100),
        "hinge": collect_hinge(),
        "phinc": collect_phinc(),
        "code": collect_code_valid(max_scan=3000, max_keep=500),
    }
    payload = json.dumps(result, indent=2, ensure_ascii=False)
    (OUT / "collection_manifest.json").write_text(payload + "\n", encoding="utf-8")
    print(payload)


if __name__ == "__main__":
    main()