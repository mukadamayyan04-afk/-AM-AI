# src/novara/data/audit.py

# src/novara/data/audit.py

"""Deterministic quality and leakage audit for prepared NOVARA JSONL splits."""
from __future__ import annotations

import argparse
import hashlib
import json
import re
import unicodedata
from collections import Counter, defaultdict
from pathlib import Path


def sha256_file(path):
    digest = hashlib.sha256()
    with Path(path).open("rb") as handle:
        for block in iter(lambda: handle.read(1024 * 1024), b""):
            digest.update(block)
    return digest.hexdigest()


def _normalized(text):
    return re.sub(r"\\s+", " ", unicodedata.normalize("NFC", text).casefold()).strip()


def _simhash(text, bits=64):
    compact = _normalized(text)
    features = (
        [compact]
        if len(compact) < 5
        else [
            compact[i : i + 5]
            for i in range(len(compact) - 4)
            if sum(ch.isalnum() for ch in compact[i : i + 5]) >= 3
        ]
    )
    if not features:
        features = [compact]
    if len(features) > 128:
        stride = (len(features) + 127) // 128
        features = features[::stride][:128]
    weights = [0] * bits
    for feature in features:
        value = int.from_bytes(
            hashlib.blake2b(feature.encode("utf-8"), digest_size=8).digest(), "big"
        )
        for bit in range(bits):
            weights[bit] += 1 if (value >> bit) & 1 else -1
    result = 0
    for bit, weight in enumerate(weights):
        if weight >= 0:
            result |= 1 << bit
    return result


def audit_splits(
    train_path,
    validation_path,
    near_duplicate_hamming=3,
    near_duplicate_sample_limit=10000,
):
    """Audit all records for exact leakage; fingerprint a bounded sample or all records.

    Set near_duplicate_sample_limit=0 to fingerprint every valid record in both
    splits. The bounded default preserves the historical 10,000-record mode.
    """
    if near_duplicate_sample_limit < 0:
        raise ValueError("near_duplicate_sample_limit must be zero (all) or positive")
    paths = {"train": Path(train_path), "validation": Path(validation_path)}
    exact = {key: set() for key in paths}
    groups = {key: set() for key in paths}
    languages = {key: Counter() for key in paths}
    counts = Counter()
    chars = Counter()
    missing = Counter()

    # Store compact indices in LSH buckets instead of repeating record tuples
    # four times. This keeps the full-corpus mode substantially more memory-safe.
    fingerprints = defaultdict(list)
    fp_signatures = []
    fp_splits = []
    fp_digests = []
    fp_previews = []
    near_pairs = []
    fingerprint_records = 0

    for split, path in paths.items():
        with path.open("r", encoding="utf-8") as handle:
            for line_number, line in enumerate(handle, 1):
                if not line.strip():
                    continue
                counts[f"{split}_records"] += 1
                try:
                    row = json.loads(line)
                except json.JSONDecodeError as exc:
                    raise ValueError(
                        f"Malformed JSONL at {path}:{line_number}: {exc}"
                    ) from exc

                text = row.get("text") if isinstance(row, dict) else None
                if not isinstance(text, str) or not text.strip():
                    counts[f"{split}_invalid_records"] += 1
                    continue

                digest = hashlib.sha256(text.encode("utf-8")).hexdigest()
                if digest in exact[split]:
                    counts[f"{split}_within_split_duplicates"] += 1
                exact[split].add(digest)

                if row.get("group_sha256"):
                    groups[split].add(row["group_sha256"])
                if not row.get("source_id") or not row.get("license") or not row.get("sha256"):
                    missing[f"{split}_records"] += 1
                languages[split][str(row.get("language", "und"))] += 1
                chars[f"{split}_characters"] += len(text)
                counts[f"{split}_empty_or_short"] += int(len(text.strip()) < 20)

                scan_all = near_duplicate_sample_limit == 0
                if scan_all or fingerprint_records < near_duplicate_sample_limit:
                    signature = _simhash(text)
                    candidate_indices = set()
                    for band in range(4):
                        candidate_indices.update(
                            fingerprints[(signature >> (band * 16)) & 0xFFFF]
                        )

                    if len(near_pairs) < 1000:
                        for prior_index in sorted(candidate_indices):
                            prior_signature = fp_signatures[prior_index]
                            distance = (signature ^ prior_signature).bit_count()
                            if distance <= near_duplicate_hamming:
                                near_pairs.append(
                                    {
                                        "split_a": fp_splits[prior_index],
                                        "split_b": split,
                                        "hamming_distance": distance,
                                        "sha256_a": fp_digests[prior_index],
                                        "sha256_b": digest,
                                        "sample_a": fp_previews[prior_index],
                                        "sample_b": text[:180],
                                        "candidate_method": "64-bit-sampled-5gram-simhash",
                                    }
                                )
                                if len(near_pairs) >= 1000:
                                    break

                    index = len(fp_signatures)
                    fp_signatures.append(signature)
                    fp_splits.append(split)
                    fp_digests.append(digest)
                    fp_previews.append(text[:180])
                    for band in range(4):
                        fingerprints[(signature >> (band * 16)) & 0xFFFF].append(index)
                    fingerprint_records += 1

    cross_exact = sorted(exact["train"] & exact["validation"])
    group_overlap = sorted(groups["train"] & groups["validation"])
    return {
        "schema_version": 1,
        "files": {
            name: {"path": str(path), "sha256": sha256_file(path)}
            for name, path in paths.items()
        },
        "counts": dict(counts),
        "characters": dict(chars),
        "language_record_counts": {
            key: dict(value) for key, value in languages.items()
        },
        "missing_provenance_records": dict(missing),
        "cross_split_exact_duplicate_count": len(cross_exact),
        "cross_split_group_leakage_count": len(group_overlap),
        "near_duplicate_candidate_count_capped": len(near_pairs),
        "near_duplicate_candidates": near_pairs,
        "near_duplicate_records_sampled": fingerprint_records,
        "near_duplicate_sample_limit": near_duplicate_sample_limit,
        "near_duplicate_method": (
            "64-bit SimHash over up to 128 evenly sampled normalized character "
            "5-grams per record; candidate signal only, manual review recommended"
        ),
        "passed": (
            not cross_exact
            and not group_overlap
            and not missing
            and not counts.get("train_within_split_duplicates", 0)
            and not counts.get("validation_within_split_duplicates", 0)
            and not counts.get("train_invalid_records", 0)
            and not counts.get("validation_invalid_records", 0)
        ),
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--train", required=True)
    parser.add_argument("--validation", required=True)
    parser.add_argument("--output", required=True)
    parser.add_argument(
        "--near-duplicate-sample-limit",
        type=int,
        default=10000,
        help="Records to fingerprint; use 0 to scan every valid record in both splits.",
    )
    args = parser.parse_args()
    result = audit_splits(
        args.train,
        args.validation,
        near_duplicate_sample_limit=args.near_duplicate_sample_limit,
    )
    Path(args.output).write_text(
        json.dumps(result, indent=2, ensure_ascii=False), encoding="utf-8"
    )
    print(json.dumps(result, indent=2, ensure_ascii=False))
    if not result["passed"]:
        raise SystemExit(2)


if __name__ == "__main__":
    main()