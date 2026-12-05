# AM NOVARA — Mega Stage 2: Dataset Preparation

This is the current three-stage execution plan agreed with the user. It supersedes the earlier numbering in `MEGA_STAGE_2_TRAINING_INTELLIGENCE.md`; that older document is retained as historical planning/evidence.

## Six original work items (Work 3 and 4 executed together)

1. IndicCorp near-duplicate manual review.
2. Dataset licensing and source-rights verification.
3+4. Combined English, Roman Hinglish and code dataset collection.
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

- Work 3+4 gate: complete source-level rights, attribution, privacy and snapshot review for the newly collected candidates before any can enter training.
- Work 5: **blocked pending source-level approvals**. A fail-closed approval register and versioned corpus builder now exist; corpus v0.1.0 is intentionally empty because zero sources passed the exact source/revision approval gate. IndicCorp v2 is explicitly on hold pending written clarification of CC0 scope for the pinned revision and underlying scraped-text rights; see docs/reports/indiccorp_v2_rights_followup.md.
- Work 6: **technical audit completed with limitations** for the four available Work 3+4 candidate files. It found 15 normalized exact-duplicate groups (17 excess rows), 0 cross-source exact-duplicate groups, and 0 near-duplicate candidates in a 10,000-record bounded sample after stricter similarity filtering. Benchmark contamination was not tested because no evaluation manifest was available; IndicCorp prepared data was unavailable in this workspace and was not re-audited.

**No final training corpus is frozen. Completion of Work 1–4 collection/audit work does not authorize pretraining; only sources approved through the rights gate may enter Work 5.**


## Work 2 — Dataset licensing and source-rights verification

**Status: complete as a technical source-rights triage and fail-closed intake policy; not legal clearance.** The full report is `docs/reports/dataset_source_rights_audit.md`. Source records in `data/sources.json` now carry explicit rights statuses and training decisions. IndicCorp v2 is held from the final corpus pending publisher clarification of CC0/version scope and underlying source rights; Simple-Stories is held pending pinned README/generation lineage; Sangraha and BPCC components are blocked pending underlying-source clearance; Indic HPLT v2 packaging terms are verified but underlying web text rights remain conditional. BPCC IN-22 test sets are explicitly excluded from training. No source is marked as blanket legally cleared. Regression checks: **8 passed** across source-rights manifest, duplicate-review and dataset-audit tests.


## Work 3 + 4 — Combined English, Roman Hinglish and code collection

**Status: bounded candidate collection and first-pass technical audit complete; all new third-party data remains quarantined pending source-level rights review.** Full report: `docs/reports/stage2_work3_4_collection_report.md`.

- English: 79 Common Pile Project Gutenberg records passed the English + Public Domain metadata filter from the first 100 rows. The source card warns that per-record metadata can be inaccurate; all remain quarantined pending per-work checks. Dataset-server rows were head-checked before/after because the endpoint does not accept historical revisions.
- Roman Hinglish: 4,795 human-generated HinGE variants (WAC/PAC generated fields excluded) and 13,669 PHINC sentences collected at immutable dataset revisions. Both source cards declare CC-BY-4.0, but HinGE's upstream IITB corpus rights and PHINC's social-media source/privacy obligations still require review.
- Code: 500 Python files from 500 unique repositories, selected from 1,000 scanned rows using a permissive-license allowlist and duplicate/test/generated filters. The source's license is repository-level and lacks an immutable repository snapshot; all rows remain candidates only.
- Pattern-based privacy scrub removed handles, email addresses, URLs and long digit sequences from Hinglish text/translation fields; zero matching patterns remained in the final bounded sample. This is not a complete privacy or moderation audit.
- Raw artifacts are in git-ignored `data/raw/stage2_work3_4/`; SHA-256 hashes and source revisions are recorded in the report JSON.

**No new source is approved for final training by this work.** Work 5 may merge only sources that pass source-level approval; unresolved candidates must remain quarantined. The v2 dataset card declares CC0, while the separate official IndicCorp page describes scraped web sources and states CC-BY-NC-4.0 at page level without explicitly identifying v2. We are not assuming that older page governs v2; this version/scope ambiguity requires publisher clarification. See docs/reports/indiccorp_v2_rights_followup.md.


## Work 5 + 6 — Versioned corpus build and final technical audit

**Work 5 status: blocked by rights gate; Work 6 status: completed on available Work 3+4 candidate files with limitations.** Full report: `docs/reports/stage2_work5_6_report.md`.

- Added `data/rights_approvals.json`; exact `source_id` + immutable `source_revision`, explicit `approved_for_training`, evidence URLs and attribution text are required before any record can enter training.
- Built corpus snapshot v0.1.0. It contains 0 train records and 0 validation records because the approval register has 0 approvals. The empty-file SHA-256 for both splits is `e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855`.
- Audited 19,043 candidate records from four available source files. 19,026 remain in a separate deterministic exact-deduplicated quarantine derivative; 17 excess rows across 15 normalized exact-duplicate groups were excluded from that derivative. Original raw files remain unchanged and git-ignored.
- All detected exact duplicate groups were within PHINC; cross-source exact duplicate groups: 0. The bounded 10,000-record near-duplicate scan returned 0 candidates after the strict secondary similarity filter; this is not a corpus-wide guarantee.
- Code sample syntax-only parse: 422 passed, 78 failed. Potential identifier-pattern matches were concentrated in code and require manual review; they are not confirmed personal data.
- Focused standard-library tests: 6 passed; `py_compile` passed. Full pytest suite was not run because pytest is unavailable in the sandbox.
- Benchmark contamination was not tested (no evaluation manifest). The git-ignored IndicCorp prepared data was not present in this workspace snapshot and was not re-audited.
- Raw candidate data and processed JSONL outputs remain excluded from GitHub. Only code, policy, manifests, and reports are committed.

**Stage 2 is not complete:** Work 5 still needs source-level rights approvals; Work 6 must be rerun with IndicCorp data restored and a pinned evaluation manifest before a final corpus freeze.