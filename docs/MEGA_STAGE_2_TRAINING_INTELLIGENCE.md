# docs/MEGA_STAGE_2_TRAINING_INTELLIGENCE.md

# docs/MEGA_STAGE_2_TRAINING_INTELLIGENCE.md

# AM NOVARA — Mega Stage 2: Training & Intelligence

This stage contains six work packages. A package is only complete when its evidence gate is met; code scaffolding is not a substitute for a trained model.

## WP 1 — Runtime verification

- The connected ProductOS sandbox runs Python 3.11.2.
- A temporary isolated environment installed pytest 9.2.0 and NumPy 2.4.6.
- An isolated Python 3.11 environment installed pytest 9.2.0, NumPy 2.4.6 and CPU PyTorch 2.15.0.
- Full suite result: **65 passed**, 3 non-blocking quantization deprecation/user warnings.
- The connected ProductOS runtime itself remains CPU-only; `torch.cuda.is_available()` is false.
- `.github/workflows/novara-tests.yml` installs CPU PyTorch and runs the complete suite on pushes, pull requests and manual dispatch. The workflow was committed and pushed, but its remote run status could not be retrieved through the connected GitHub Actions integration (404); no remote CI pass is claimed.

## WP 2 — Larger, reviewed pretraining data

### Selected candidate

`ai4bharat/sangraha`, pinned to revision `8b813c3f62d37b2fa174d68c31e8b35ae2fe85e8`, declares CC-BY-4.0 in its official dataset card. Its `verified`, `unverified` and `synthetic` components have different provenance profiles and must remain separate.

The initial Sangraha `verified` rows API attempt was blocked: the service tried to scan about 966 MB, exceeding its 300 MB scan limit, and its preview endpoint returned 500. No Sangraha records were retained. A future intake needs a range-capable reader over immutable revision-addressed Parquet files. The `unverified` component stays excluded pending upstream terms and quality review; the `synthetic` component stays separate because it includes translations and transliterations.

### Reacquired IndicCorp v2 sample

A larger sample was successfully reacquired from immutable revision `2d7285e6ce14fdb3fb2449c9f89427b9f582ac3f` using five evenly spaced 4 MiB ranges per language across 11 Indic languages:

- 275,089 raw records and 226,331,762 UTF-8 text bytes.
- Prepared output: 275,901 train records and 5,591 validation records (44 long documents split into chunks).
- 36 exact duplicates removed; 1,590 short records filtered; 1 low-quality row filtered.
- Audit: 0 cross-split exact duplicates, 0 group leakage, 0 missing provenance; one approximate near-duplicate candidate in the 10,000-record fingerprint sample, within train only and requiring manual review.
- Native 32K tokenizer encoding produced **69,302,038 train tokens** and **1,389,777 validation tokens**; max token ID 31,999. Memory-mapped token-stream batch checks passed.
- This is about **1.66 training tokens per 42M model parameter**. A commonly cited 20-token/parameter compute-optimal heuristic would be about 834M train tokens; it is a planning heuristic, not a hard law. Current sample is far below that scale.
- The sample has no English records, so English, Roman Hinglish and code coverage still need reviewed sources.
- The publisher declares CC0-1.0; this is still a bounded sample, and source-level rights review remains required.

The raw and prepared JSONL files are in ignored `data/raw/` and `data/processed/` paths, not committed to Git. Re-run `python -m novara.data.indiccorp_intake --bytes-per-range 4194304 --ranges-per-language 5 --output data/raw/indiccorp_v2_sample_4m_x5.jsonl --manifest docs/reports/indiccorp_v2_sample_4m_x5_intake.json --output-dir data/processed/indiccorp_v2_sample_4m_x5` if the sandbox data is absent. Audit reports are committed under `docs/reports/`.

## WP 3 — Verified GPU environment

The ProductOS sandbox currently has no `nvidia-smi` executable and no PyTorch package. A real GPU run requires a separate verified CUDA environment. The existing preflight and `--require-cuda` gate must remain fail-closed; never report CPU as a substitute for the 42M run.

## WP 4 — 42M foundation pretraining

The existing launcher validates dataset hashes, schema, leakage, tokenizer identity and hardware before training. It must only run after WP 2 and WP 3 gates pass. No 42M pretraining run or useful base checkpoint is claimed yet.

## WP 5 — Approved instruction dataset

Prepare separate train and validation instruction data with per-record source/license provenance. Review factual quality, language coverage, privacy, safety, duplicates and benchmark contamination. The existing SFT formatter supports assistant-only loss masking; it does not create or license training examples.

## WP 6 — Actual SFT run

Run only from a real NOVARA base checkpoint and an approved instruction dataset. Record the base checkpoint hash, tokenizer identity, dataset manifest hashes, hardware, hyperparameters, validation loss/perplexity and best/latest checkpoint hashes. No SFT run is claimed yet.

## Current gate summary

| Work package | Status | Evidence / blocker |
|---|---|---|
| 1. Runtime verification | <strong>Passed locally</strong> | 65/65 full tests pass in isolated CPU PyTorch environment; GitHub Actions run still pending |
| 2. Larger reviewed data | Partial | 275,089 raw records / 69.3M train tokens reacquired and audited; English coverage, near-duplicate review and broader source review remain |
| 3. GPU environment | Blocked | No CUDA GPU exposed in ProductOS sandbox |
| 4. 42M pretraining | Blocked | Requires WP 2 and WP 3 |
| 5. Approved SFT data | Pending | No approved instruction corpus supplied or imported |
| 6. SFT training | Blocked | Requires a real base checkpoint and WP 5 |

No model-quality, reasoning, or safety capability claim should be made from tokenizer tests or pipeline checks.

## WP 2A + WP 2B — Near-duplicate and source-rights review (updated 2026-12-05)

### WP 2A — IndicCorp v2 full-split near-duplicate review

- Reacquired the bounded sample from immutable revision `2d7285e6ce14fdb3fb2449c9f89427b9f582ac3f` using five evenly spaced 4 MiB ranges per language across 11 Indic languages.
- Reproduced the original prepared train and validation SHA-256 hashes exactly. The first Assamese dash/arrow duplicate variant was confirmed and removed from a derivative.
- Added a full-split mode to `novara.data.audit` (`--near-duplicate-sample-limit 0`) and updated the pretraining launcher to require a full scan and refuse unresolved candidate pairs.
- Full scan of the earlier reviewed set fingerprinted 281,491 records and surfaced 325 candidate pairs. Nine additional within-train punctuation/navigation/spacing-only variants were confirmed and removed from a separate derivative. Two other candidates were retained because the difference changes word boundaries and needs native-language review.
- Final reviewed train: 275,891 records, SHA-256 `b7b5facdb6239d86245bdbffb805ff3349ba686a5117361ddc4094318fbd30d3`. Validation remains 5,591 records, SHA-256 `4c6a63d5661c895754d65356396af951afec4766ac0c57e623d814d5fc918ab5`.
- Full scan of the final derivative fingerprinted 281,482 records and surfaced 314 candidates: 297 train/train, 16 train/validation, 1 validation/validation. There were zero exact cross-split duplicate hashes, zero group overlap and zero missing provenance. Two train/validation pairs have SequenceMatcher similarity at or above 0.95; all validation-involving candidates were inspected, but none were automatically removed because source URLs/document IDs are unavailable and template-like records may encode different place-specific facts.
- The 297 train/train candidate pairs have not all been manually adjudicated. The base audit's `passed=true` does not clear these near-duplicate candidates.
- Evidence: `docs/reports/indiccorp_full_near_duplicate_review.md`, redacted pair register `docs/reports/indiccorp_v2_sample_4m_x5_full_reviewed_audit_summary.json`, explicit keep/drop decisions `docs/reports/indiccorp_full_near_duplicate_decisions.json`, and reproduction tool `src/novara/data/reconcile_reviewed_duplicates.py`. Full local audit output with text previews is not committed.

### WP 2B — Public source and licensing cross-check

- **IndicCorp v2:** the exact pinned card declares CC0 for datasets created as part of the work. AI4Bharat's general IndicCorp page describes scraped web sources and displays CC-BY-NC-4.0, but does not explicitly scope that license to v2. Keep the sample quarantined pending written publisher clarification and source-level rights.
- **Sangraha:** official card declares CC-BY-4.0 and separates Verified, Unverified and Synthetic components. Keep components separate; underlying source rights and attribution still require review.
- **BPCC:** official card distinguishes CC0 packaging from underlying text and explicitly says the publisher does not own extracted text. Component-level upstream rights review remains required; IN-22 stays evaluation-only.
- **HinGE:** official card declares CC-BY-4.0 and identifies the IITB English-Hindi corpus as the source. The official IITB page declares CC-BY-NC-4.0 and says constituent corpora retain their own licenses. Keep HinGE quarantined pending upstream non-commercial and component-level source/derivative review.
- **PHINC:** official card declares CC-BY-4.0 and describes social-media code-mixed text. Original post provenance, privacy and moderation remain separate review requirements.
- **Common Pile Project Gutenberg:** its own card warns that inaccurate metadata and license laundering can mislabel individual documents. Verify each work against its original record and relevant jurisdiction.
- **Code-valid:** its card says licenses are repository-level, no repository snapshot date is provided, and generated/vendor files may remain. Verify each repository snapshot and license applicability.
- **Simple-Stories-Eng-Hin:** exact pinned card and generation/source lineage remain unavailable for independent verification; keep on hold.

### Review outcome and gate

- The initial surfaced duplicate and nine additional formatting/navigation-only variants are **reproduced and removed from a separate reviewed derivative**. Full-split scan is complete; 314 SimHash candidates remain under review, so deduplication is not complete.
- Source-rights triage is documented, but it is **not legal advice, legal clearance, or publisher permission**.
- `data/rights_approvals.json` remains empty. No third-party source is promoted to training-approved status.
- IndicCorp v2 and all Stage 2 third-party candidates remain quarantined pending source-specific rights and attribution evidence.
- The ProductOS sandbox is CPU-only; no 42M pretraining has been run. No model-quality, reasoning or safety capability claim is made.