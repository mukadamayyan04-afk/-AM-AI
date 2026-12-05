# docs/reports/stage2_work5_6_report.md

# AM NOVARA — Mega Stage 2 Work 5 + 6 Report

**Audit date:** 2026-12-05  
**Corpus version:** 0.1.0  
**Overall status:** Work 5 blocked by source-rights gate; Work 6 technical audit completed with limitations.

## Executive result

The current intake contains **19,043 candidate records** across four non-empty source files. The fail-closed rights approval register contains **0 approvals**, so **0 records are approved for training**. The versioned corpus snapshot is intentionally empty: train = 0, validation = 0. This is a correct safety outcome, not a successful training-data merge.

No source has been promoted based only on a dataset-card or repository license label. Raw candidates remain quarantined and git-ignored.

## Candidate inventory

| Source | Records | Decision |
|---|---:|---|
| razhan-code-valid-permissive-license-sample | 500 | Quarantined: per-repository license/snapshot and code review required |
| common-pile-project-gutenberg-candidate | 79 | Quarantined: verify each work and jurisdiction-specific status |
| lingoiitgn-hinge-human-generated | 4,795 | Quarantined: upstream IITB source terms still need confirmation |
| lingoiitgn-phinc | 13,669 | Quarantined: social-media origin, rights, privacy and moderation review required |

Language counts: python=500, en=79, roman_hinglish=18,464.

## Work 5 — Versioned corpus build

**Status: blocked — no source-level approvals.**

- Created data/rights_approvals.json with an empty approval list and strict schema.
- A record can be admitted only when an approval exactly matches source_id and immutable source_revision, is marked approved_for_training, explicitly sets underlying_rights_reviewed=true and pretraining_permitted=true, supplies HTTPS evidence URLs, non-empty attribution text and review_scope, and includes an ISO-format review_date.
- Built data/processed/final_corpus_v0.1.0/ with train.jsonl, validation.jsonl, and corpus_manifest.json.
- Both train and validation files contain 0 records and have the SHA-256 of an empty file: e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855.
- The quarantined deterministic exact-dedup derivative contains 19,026 records; the original raw files were not modified.

## Work 6 — Technical quality audit

**Status: completed on available Work 3+4 candidate files, with explicit limitations.**

### Exact and near duplicates

- Found 15 normalized exact-duplicate groups and 17 excess records.
- All detected exact duplicate groups are within the PHINC source; cross-source exact-duplicate groups: 0.
- Deterministic keep-first policy generated a separate quarantined derivative and recorded every dropped row in exact_duplicate_decisions.json. This is an automated normalization/dedup decision, not human review or legal approval.
- Approximate near-duplicate scan sampled 10,000 records using SimHash/LSH, then a stricter sampled 5-gram Jaccard and length-ratio filter. Candidate pairs: 0. This does not prove the full corpus has no near-duplicates.

### Quality and code checks

- 231 records are shorter than 20 characters; 70 exceed 100,000 characters.
- 1 record contains a Unicode replacement character; 1 record contains a disallowed control character.
- Python syntax-only parse: 422 passed, 78 failed. Parsing does not execute code and does not prove code quality or safety.
- Missing required provenance fields: 0; malformed/invalid rows: 0.

### Potential identifier-pattern matches

The scanner found pattern matches in candidate text; these are **not confirmed personal data** and require manual review. The code sample accounts for most matches: {"email": 81, "long_digit_sequence": 148, "social_handle": 1601, "url": 430}. Code decorators and documentation URLs can trigger handle/URL patterns; email-like strings may be author contact details. HingE and PHINC text had zero matches for these four patterns after the existing scrub. Pattern checks do not replace a privacy audit.

## Explicitly not claimed

- No blanket legal clearance or legal opinion.
- No benchmark-contamination result: no evaluation-set manifest was available in this workspace.
- No train/validation leakage result: neither split has admitted records.
- No complete near-duplicate guarantee.
- No re-audit of the IndicCorp prepared files: those git-ignored data files are not present in this workspace snapshot. The prior IndicCorp audit report remains separate.
- No training run or tokenizer retraining was performed.

## Tests and reproducibility

- py_compile passed for the builder and focused test module.
- Focused standard-library tests: **6 passed**.
- Full pytest suite was not run; pytest is not installed in this sandbox.
- Reproduce with:
  PYTHONPATH=src python3 -m novara.data.build_stage2_final_corpus --version 0.1.0 --near-duplicate-sample 10000
  PYTHONPATH=src python3 tests/test_stage2_work5_6.py -v

## Remaining blockers before corpus freeze

1. Complete source-level rights and attribution review for each exact source revision.
2. Resolve PHINC social-media provenance/privacy/moderation obligations.
3. Verify HinGE upstream IITB corpus rights.
4. Verify each Gutenberg work and relevant jurisdiction.
5. Verify each code repository's immutable source snapshot and file-level applicability of license; review generated/vendor content and email-like strings.
6. Restore or reacquire the reviewed IndicCorp prepared data to this workspace and rerun its full audit before including it in any final corpus.
7. Resolve IndicCorp v2 CC0/version scope with the publisher and obtain source-level rights/provenance clarification before admitting its bounded sample.
8. Supply a pinned evaluation manifest for contamination checks, then create lineage-aware train/validation splits only after sources are approved.