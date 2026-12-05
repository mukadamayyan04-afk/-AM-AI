# docs/MEGA_STAGE_2_DATASET_PREPARATION.md

# AM NOVARA — Mega Stage 2: Dataset Preparation

This is the current three-stage execution plan agreed with the user. It supersedes the earlier numbering in `MEGA_STAGE_2_TRAINING_INTELLIGENCE.md`; that older document is retained as historical planning/evidence.

## Six work items

1. IndicCorp near-duplicate manual review.
2. Dataset licensing and source-rights verification.
3. English dataset collection.
4. Roman Hinglish and code dataset expansion.
5. Merge reviewed multilingual datasets into a versioned final corpus.
6. Final cleaning, deduplication and quality audit.

## Work 1 — Near-duplicate manual review

**Status: complete for the single candidate surfaced by the existing bounded detector.**

- Reviewed the one candidate pair in `indiccorp_v2_sample_4m_x5_quality_audit.json`.
- Both Assamese rows contain the same sentence; the second adds only a decorative leading emoji.
- Kept the first source variant and dropped the second using its exact text SHA-256.
- Decision record: `docs/reports/indiccorp_near_duplicate_manual_review.json`.
- Reproducible hash-pinned tool: `src/novara/data/review_near_duplicates.py`.
- Reviewed output: `data/processed/indiccorp_v2_sample_4m_x5/train.reviewed.jsonl` (ignored data artifact; not committed).
- Reviewed train count: 275,900; validation count: 5,591.
- Reviewed train SHA-256: `58bab23c005073eca42a58f08994fa696e71db266f97e997134772d318f59423`.
- Re-audit: zero surfaced near-duplicate candidates, zero cross-split exact duplicates, zero group leakage, zero missing provenance; audit passed.
- Audit report: `docs/reports/indiccorp_v2_sample_4m_x5_reviewed_quality_audit.json`.
- Focused regression tests: **7 passed** (review tool + dataset audit tests).

### Important scope limitation

The SimHash detector samples at most 10,000 records. This review resolves the one candidate surfaced by that scan; it does not prove that the entire 275K-record corpus is free of near-duplicates. The detector's sample strategy should be expanded before final corpus freeze.

### Reproduce

```bash
PYTHONPATH=src python -m novara.data.review_near_duplicates \
  --input data/processed/indiccorp_v2_sample_4m_x5/train.jsonl \
  --decisions docs/reports/indiccorp_near_duplicate_manual_review.json \
  --output data/processed/indiccorp_v2_sample_4m_x5/train.reviewed.jsonl

PYTHONPATH=src python -m novara.data.audit \
  --train data/processed/indiccorp_v2_sample_4m_x5/train.reviewed.jsonl \
  --validation data/processed/indiccorp_v2_sample_4m_x5/validation.jsonl \
  --output docs/reports/indiccorp_v2_sample_4m_x5_reviewed_quality_audit.json
```

## Remaining work

- Work 2: source-level rights and license review across all candidate sources.
- Work 3: acquire and review an English corpus with immutable revision, source provenance and compatible terms.
- Work 4: acquire and review naturally authored Roman Hinglish and code sources; keep synthetic tokenizer seeds separate from pretraining data.
- Work 5: merge only approved sources with source-aware weights/quotas and versioned manifests.
- Work 6: run comprehensive exact and near-duplicate checks, contamination/leakage checks, language balance, quality filtering and final SHA-256 manifests.

**No final training corpus is frozen, and no pretraining is authorized by completion of Work 1 alone.**

## Work 2 — Dataset source-rights verification

**Status: partial; no new source cleared for unconditional inclusion.** A preliminary source-rights triage is recorded in `docs/reports/dataset_source_rights_review.md`. IndicCorp v2, Sangraha and BPCC have publisher-level license declarations, but underlying source rights still need review. Sangraha components must remain separate; BPCC packaging terms do not clear underlying text, and IN-22 is evaluation-only. The exact pinned Simple-Stories-Eng-Hin card and generation provenance still need verification. Unverified Indic HPLT mirror remains blocked.


## Work 3 — English dataset collection

**Status: candidate identified; collection not started and source not approved.** A Project Gutenberg English subset distributed through Common Pile has record-level provenance fields and is documented as an unmodified copy of upstream commit `3cdf687`. The upstream card warns that some per-record license metadata may be inaccurate, so each work must be screened before ingestion. Candidate assessment: `docs/reports/english_corpus_candidate_review.md`. No records from this candidate have been added to training data.


## Work 2 — Dataset licensing and source-rights verification

**Status: complete as a technical source-rights triage and fail-closed intake policy; not legal clearance.** The full report is `docs/reports/dataset_source_rights_audit.md`. Source records in `data/sources.json` now carry explicit rights statuses and training decisions. IndicCorp v2 is conditional pilot only; Simple-Stories is held pending pinned README/generation lineage; Sangraha and BPCC components are blocked pending underlying-source clearance; Indic HPLT v2 packaging terms are verified but underlying web text rights remain conditional. BPCC IN-22 test sets are explicitly excluded from training. No source is marked as blanket legally cleared. Regression checks: **8 passed** across source-rights manifest, duplicate-review and dataset-audit tests.
