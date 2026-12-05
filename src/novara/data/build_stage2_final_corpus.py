# src/novara/data/build_stage2_final_corpus.py

"""Build a fail-closed NOVARA corpus snapshot and audit quarantined candidates.

No candidate is eligible unless data/rights_approvals.json contains an exact
source_id + source_revision approval with evidence and attribution conditions.
This tool never treats a dataset-card label as blanket permission.
"""
from __future__ import annotations
import argparse, ast, hashlib, json, re, unicodedata
from collections import Counter, defaultdict
from datetime import date
from pathlib import Path
from urllib.parse import urlsplit

ROOT = Path(__file__).resolve().parents[3]
CANDIDATE_DIR = ROOT / "data/raw/stage2_work3_4"
APPROVALS = ROOT / "data/rights_approvals.json"
DEFAULT_OUT = ROOT / "data/processed/final_corpus_v0.1.0"
PATTERNS = {
    "email": re.compile(r"[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}"),
    "url": re.compile(r"https?://\S+", re.I),
    "long_digit_sequence": re.compile(r"\b\d{7,}\b"),
    "social_handle": re.compile(r"(?<!\w)@[A-Za-z0-9_.-]{2,}"),
}

def sha_bytes(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()

def sha_file(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as f:
        for block in iter(lambda: f.read(1024 * 1024), b""):
            h.update(block)
    return h.hexdigest()

def norm(text: str) -> str:
    return re.sub(r"\s+", " ", unicodedata.normalize("NFC", text).casefold()).strip()

def sampled_ngrams(text: str, limit: int = 512) -> set[str]:
    s = norm(text)
    n = max(1, len(s) - 4)
    count = min(limit, n)
    positions = {(i * (n - 1)) // max(1, count - 1) for i in range(count)}
    return {s[pos:pos + 5] for pos in positions if len(s[pos:pos + 5]) == 5}

def simhash(text: str) -> int:
    s = norm(text)
    if not s:
        return 0
    # Sample up to 128 evenly spaced character 5-grams; deterministic and bounded.
    n = max(1, len(s) - 4)
    count = min(128, n)
    positions = sorted({(i * (n - 1)) // max(1, count - 1) for i in range(count)})
    weights = [0] * 64
    for pos in positions:
        gram = s[pos:pos + 5]
        if not gram:
            continue
        value = int.from_bytes(hashlib.blake2b(gram.encode("utf-8"), digest_size=8).digest(), "big")
        for bit in range(64):
            weights[bit] += 1 if (value >> bit) & 1 else -1
    out = 0
    for bit, weight in enumerate(weights):
        if weight >= 0:
            out |= 1 << bit
    return out

def write_quarantine_snapshot(rows, output_dir: Path):
    """Preserve every source row; surface exact-normalized groups for human review.

    No row is deleted or promoted to train/validation by this helper.
    """
    output_dir.mkdir(parents=True, exist_ok=True)
    grouped = defaultdict(list)
    for index, (filename, line_no, row) in enumerate(rows):
        digest = sha_bytes(norm(row["text"]).encode("utf-8"))
        grouped[digest].append({
            "file": filename, "row": line_no, "source_id": row.get("source_id"),
            "source_revision": row.get("source_revision"),
            "text_sha256": sha_bytes(row["text"].encode("utf-8")),
        })
    review_groups = [
        {"normalized_text_sha256": digest, "records": members,
         "status": "unresolved", "decision": None}
        for digest, members in sorted(grouped.items()) if len(members) > 1
    ]
    snapshot = output_dir / "quarantine_all_records.jsonl"
    with snapshot.open("w", encoding="utf-8") as handle:
        for _, _, row in rows:
            handle.write(json.dumps(row, ensure_ascii=False, sort_keys=True) + "\\n")
    queue = output_dir / "exact_duplicate_review_queue.json"
    queue.write_text(json.dumps({
        "schema_version": 1,
        "policy": "NFC + casefold + whitespace normalization; candidate groups only; no automatic deletion",
        "automatic_deletion": False,
        "groups": review_groups,
        "candidate_group_count": len(review_groups),
    }, indent=2, ensure_ascii=False) + "\\n", encoding="utf-8")
    return snapshot, queue, review_groups


def load_rows(path: Path):
    rows = []
    with path.open("r", encoding="utf-8") as f:
        for line_no, line in enumerate(f, 1):
            if not line.strip():
                continue
            try:
                row = json.loads(line)
            except json.JSONDecodeError as exc:
                raise ValueError(f"Malformed JSON: {path}:{line_no}: {exc}") from exc
            if not isinstance(row, dict):
                raise ValueError(f"Non-object JSON row: {path}:{line_no}")
            rows.append(row)
    return rows

def load_approvals():
    if not APPROVALS.exists():
        return []
    payload = json.loads(APPROVALS.read_text(encoding="utf-8"))
    if payload.get("schema_version") != 1 or not isinstance(payload.get("approvals"), list):
        raise ValueError("rights_approvals.json must use schema_version=1 and an approvals array")
    return payload["approvals"]

def approved(row, approvals):
    """Require an exact revision and explicit underlying-rights/pretraining evidence."""
    for item in approvals:
        evidence = item.get("evidence_urls")
        def valid_https_url(url):
            if not isinstance(url, str) or url != url.strip():
                return False
            try:
                parsed = urlsplit(url)
                return parsed.scheme == "https" and bool(parsed.hostname)
            except ValueError:
                return False

        valid_evidence = (
            isinstance(evidence, list)
            and bool(evidence)
            and all(valid_https_url(url) for url in evidence)
        )
        review_date = item.get("review_date")
        try:
            valid_date = (
                isinstance(review_date, str)
                and date.fromisoformat(review_date).isoformat() == review_date
            )
        except ValueError:
            valid_date = False
        if (
            item.get("source_id") == row.get("source_id")
            and item.get("source_revision") == row.get("source_revision")
            and item.get("status") == "approved_for_training"
            and item.get("underlying_rights_reviewed") is True
            and item.get("pretraining_permitted") is True
            and valid_evidence
            and isinstance(item.get("attribution_text"), str)
            and bool(item.get("attribution_text").strip())
            and isinstance(item.get("review_scope"), str)
            and bool(item.get("review_scope").strip())
            and valid_date
        ):
            return True
    return False

def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--version", default="0.1.0")
    ap.add_argument("--output-dir", default=str(DEFAULT_OUT))
    ap.add_argument("--near-duplicate-sample", type=int, default=10000)
    args = ap.parse_args()
    out = Path(args.output_dir)
    approvals = load_approvals()
    files = sorted(CANDIDATE_DIR.glob("*.jsonl"))
    all_rows, source_stats, file_stats = [], Counter(), {}
    invalid = []
    for path in files:
        rows = load_rows(path)
        digest = sha_file(path)
        file_stats[path.name] = {"path": str(path.relative_to(ROOT)), "records": len(rows),
                                 "file_bytes": path.stat().st_size, "sha256": digest}
        for idx, row in enumerate(rows):
            text = row.get("text")
            if not isinstance(text, str) or not text.strip():
                invalid.append({"file": path.name, "row": idx + 1, "reason": "missing_or_empty_text"})
                continue
            source_id = row.get("source_id") or "missing"
            source_stats[source_id] += 1
            all_rows.append((path.name, idx + 1, row))
    exact = defaultdict(list)
    languages, source_counts, privacy = Counter(), Counter(), Counter()
    privacy_by_source, quality = defaultdict(Counter), Counter()
    quality_by_source = defaultdict(Counter)
    code_parse = Counter()
    eligible, quarantined = [], []
    for filename, line_no, row in all_rows:
        text = row["text"]
        digest = sha_bytes(text.encode("utf-8"))
        normalized_digest = sha_bytes(norm(text).encode("utf-8"))
        exact[normalized_digest].append({"file": filename, "row": line_no,
                                         "source_id": row.get("source_id"),
                                         "text_sha256": digest})
        language = str(row.get("language", "und"))
        languages[language] += 1
        source_counts[str(row.get("source_id", "missing"))] += 1
        quality["records"] += 1
        quality["characters"] += len(text)
        source_key = str(row.get("source_id", "missing"))
        for key, condition in {
            "under_20_chars": len(text.strip()) < 20,
            "over_100k_chars": len(text) > 100000,
            "replacement_char_records": "\ufffd" in text,
            "control_char_records": any(ord(c) < 32 and c not in "\n\r\t" for c in text),
        }.items():
            quality[key] += int(condition)
            quality_by_source[source_key][key] += int(condition)
        for label, pattern in PATTERNS.items():
            hits = pattern.findall(text)
            if label == "social_handle":
                hits = [hit for hit in hits if hit.lower() != "@user"]
            privacy[label] += len(hits)
            privacy_by_source[source_key][label] += len(hits)
        if language == "python":
            try:
                ast.parse(text)
                code_parse["ast_parse_success"] += 1
            except SyntaxError:
                code_parse["ast_parse_failure"] += 1
        (eligible if approved(row, approvals) else quarantined).append(row)

    duplicate_groups = [v for v in exact.values() if len(v) > 1]
    duplicate_rows = sum(len(v) - 1 for v in duplicate_groups)
    # Deterministic round-robin sample across source groups to avoid first-source bias.
    grouped = defaultdict(list)
    for item in all_rows:
        grouped[str(item[2].get("source_id", "missing"))].append(item)
    source_order = sorted(grouped)
    sample = []
    cursor = 0
    while len(sample) < args.near_duplicate_sample:
        added = False
        for source in source_order:
            if cursor < len(grouped[source]):
                sample.append(grouped[source][cursor])
                added = True
                if len(sample) >= args.near_duplicate_sample:
                    break
        if not added:
            break
        cursor += 1
    buckets, near = defaultdict(list), []
    for filename, line_no, row in sample:
        sig = simhash(row["text"])
        candidates = {}
        for band in range(4):
            for prior in buckets[(sig >> (band * 16)) & 0xffff]:
                candidates[(prior["file"], prior["row"])] = prior
        for prior in candidates.values():
            distance = (sig ^ prior["simhash"]).bit_count()
            if distance > 3:
                continue
            prior_text = prior["text"]
            current_text = row["text"]
            if min(len(prior_text), len(current_text)) < 80:
                continue
            if min(len(prior_text), len(current_text)) / max(len(prior_text), len(current_text)) < 0.5:
                continue
            grams_a, grams_b = sampled_ngrams(prior_text), sampled_ngrams(current_text)
            union = grams_a | grams_b
            jaccard = (len(grams_a & grams_b) / len(union)) if union else 1.0
            if jaccard >= 0.80 and norm(prior_text) != norm(current_text):
                near.append({"file_a": prior["file"], "row_a": prior["row"],
                             "source_a": prior["source_id"], "file_b": filename,
                             "row_b": line_no, "source_b": row.get("source_id"),
                             "hamming_distance": distance, "sampled_5gram_jaccard": round(jaccard, 4),
                             "sha256_a": prior["sha256"],
                             "sha256_b": sha_bytes(current_text.encode("utf-8"))})
                if len(near) >= 1000:
                    break
        entry = {"file": filename, "row": line_no, "source_id": row.get("source_id"),
                 "text": row["text"], "simhash": sig,
                 "sha256": sha_bytes(row["text"].encode("utf-8"))}
        for band in range(4):
            buckets[(sig >> (band * 16)) & 0xffff].append(entry)

    # Preserve every candidate row. Exact-normalized matches are review candidates,
    # not automatic deletion decisions; originals and lineage remain intact.
    out.mkdir(parents=True, exist_ok=True)
    quarantine_path, duplicate_review_path, duplicate_review_groups = write_quarantine_snapshot(all_rows, out)
    duplicate_review_count = sum(len(group["records"]) - 1 for group in duplicate_review_groups)
    train_path, val_path = out / "train.jsonl", out / "validation.jsonl"
    # Do not split records until there is an approved corpus and a split-by-lineage policy.
    train_path.write_text("", encoding="utf-8")
    val_path.write_text("", encoding="utf-8")
    manifest = {
        "schema_version": 1, "corpus_name": "AM NOVARA", "corpus_version": args.version,
        "status": "blocked_no_approved_sources" if not eligible else "pilot_requires_split_and_review",
        "training_eligible_records": len(eligible),
        "quarantined_candidate_records": len(quarantined),
        "train_records": 0, "validation_records": 0,
        "files": {
            "train": {"path": str(train_path.relative_to(ROOT)), "records": 0, "sha256": sha_file(train_path)},
            "validation": {"path": str(val_path.relative_to(ROOT)), "records": 0, "sha256": sha_file(val_path)},
        },
        "rights_approval_policy": "Exact source_id + immutable source_revision + approved_for_training + evidence_urls + attribution_text required",
        "rights_approvals_loaded": len(approvals),
        "candidate_files": file_stats,
        "quarantine_preserved": {"path": str(quarantine_path.relative_to(ROOT)), "records": len(all_rows), "sha256": sha_file(quarantine_path)},
        "exact_duplicate_review_queue": {"path": str(duplicate_review_path.relative_to(ROOT)), "candidate_groups": len(duplicate_review_groups), "candidate_excess_records": duplicate_review_count, "sha256": sha_file(duplicate_review_path)},
        "excluded_sources": dict(source_counts),
        "note": "No source was silently promoted. All candidate records remain in the quarantine snapshot; no exact-normalized candidate is automatically deleted and no unapproved text enters the train/validation snapshot."
    }
    (out / "corpus_manifest.json").write_text(json.dumps(manifest, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    audit = {
        "schema_version": 1, "audit_date": "2026-12-05",
        "scope": "All JSONL files under data/raw/stage2_work3_4; this does not include the unavailable git-ignored IndicCorp prepared sample.",
        "candidate_records": len(all_rows), "source_counts": dict(source_counts),
        "language_counts": dict(languages), "quality": dict(quality),
        "privacy_pattern_matches_in_text": dict(privacy),
        "privacy_pattern_matches_by_source": {k: dict(v) for k, v in privacy_by_source.items()},
        "quality_flags_by_source": {k: dict(v) for k, v in quality_by_source.items()},
        "exact_duplicate_groups_after_NFC_casefold_whitespace_normalization": len(duplicate_groups),
        "exact_duplicate_excess_records": duplicate_rows,
        "cross_source_exact_duplicate_groups": sum(1 for group in duplicate_groups if len({item.get("source_id") for item in group}) > 1),
        "exact_duplicate_group_examples": duplicate_groups[:25],
        "exact_duplicate_policy": "NFC + casefold + whitespace normalization; groups are queued for human review; no automatic deletion; all source rows remain in quarantine",
        "exact_duplicate_review_queue_path": str(duplicate_review_path.relative_to(ROOT)),
        "exact_duplicate_review_queue_sha256": sha_file(duplicate_review_path),
        "near_duplicate": {
            "method": "64-bit SimHash over up to 128 evenly spaced normalized character 5-grams; LSH 4x16-bit bands; Hamming threshold <=3 followed by sampled 5-gram Jaccard >=0.80 and length-ratio >=0.50",
            "sampled_records": len(sample), "candidate_pairs_capped": len(near),
            "candidate_pairs": near[:100],
            "limitation": "Near-duplicate detection is approximate and sample-bounded; candidates require manual review."
        },
        "python_code_syntax": dict(code_parse),
        "provenance_missing_records": sum(not all(row.get(k) for k in ("source_id", "source_revision", "source_url", "license", "attribution", "rights_status")) for _, _, row in all_rows),
        "invalid_records": invalid,
        "benchmark_contamination": "not_run_no_evaluation_manifest_available_in_current_workspace",
        "train_validation_leakage": "not_applicable_no_training_or_validation_records_admitted",
        "work5": {"status": manifest["status"], "approved_records": len(eligible),
                  "quarantined_records": len(quarantined)},
        "work6_technical_audit_status": "completed_with_limitations",
        "limitations": [
            "Only the four Work 3+4 candidate JSONL files currently present in the workspace were audited.",
            "The IndicCorp prepared data files are git-ignored and are not present in this workspace snapshot; prior IndicCorp audit reports were not re-run.",
            "No source-level legal clearance is provided by this technical audit.",
            "Pattern matching is not a complete PII or privacy audit.",
            "No benchmark contamination test was possible because no evaluation-set manifest was available.",
            "Near-duplicate search is approximate and bounded to the configured deterministic sample."
        ]
    }
    (out / "quality_audit.json").write_text(json.dumps(audit, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    print(json.dumps({"manifest": manifest, "audit_summary": {k:v for k,v in audit.items() if k not in ("exact_duplicate_group_examples", "near_duplicate")}, "near_duplicate_summary": {k:v for k,v in audit["near_duplicate"].items() if k != "candidate_pairs"}}, indent=2, ensure_ascii=False))

if __name__ == "__main__":
    main()