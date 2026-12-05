# Mega Stage 1 — Work Package 2/8: Dataset Collection, Cleaning & Deduplication

## Scope
Harden NOVARA's source-traceable text intake and prepared-corpus quality gates. Existing bounded, revision-pinned pilot datasets were reprocessed; no new third-party corpus was added or granted training approval by this work package.

## Implemented
- Added a contentfulness filter to reject separator/noise-only records while retaining Unicode letters and digits across scripts.
- Added deterministic train/validation audit for exact duplicate leakage, group leakage, missing provenance, malformed JSONL, short/invalid rows, language counts, character counts, and SHA-256 file integrity.
- Added a conservative near-duplicate candidate report using 64-bit SimHash over up to 128 evenly sampled character 5-grams; punctuation-only windows are ignored. This is a review signal, not automatic deletion or a semantic duplicate guarantee.
- Upgraded prepared dataset manifests to schema v3 with source SHA-256, output SHA-256 values, split strategy, and exact-deduplication method.
- Reprocessed the existing bounded IndicCorp v2 and Simple-Stories pilot datasets with deterministic group splitting and disk-backed exact deduplication.

## Audited pilot results
- IndicCorp v2: 81,911 train records and 1,639 validation records across 11 Indic language labels; 0 cross-split exact duplicates; 0 group leakage; 0 missing provenance records; 1 near-duplicate candidate in the 10,000-record fingerprint sample, within train only.
- Simple-Stories English/Hindi: 12,026 train records and 216 validation records; 0 cross-split exact duplicates; 0 group leakage; 0 missing provenance records; 0 near-duplicate candidates in the fingerprint sample.
- Reports: `docs/reports/indiccorp_dataset_quality_audit.json` and `docs/reports/simple_stories_dataset_quality_audit.json`.

## Limitations and gates
- Both datasets remain bounded pilots, not sufficient general-purpose pretraining corpora.
- IndicCorp's CC0 is a publisher declaration; source-level rights still require care. Simple-Stories has a declared MIT license but limited independent provenance. See `data/sources.json` and `docs/DATA_GOVERNANCE.md`.
- Near-duplicate checking samples up to 10,000 records per audit and is approximate; it does not prove corpus-wide semantic uniqueness.
- No additional source was imported without an adequate license/provenance review. The larger approved training corpus remains a later gate.

## Independence
No AM HAIRA tokenizer, vocabulary, corpus, token IDs, tokenized data, checkpoints, or optimizer states were used.