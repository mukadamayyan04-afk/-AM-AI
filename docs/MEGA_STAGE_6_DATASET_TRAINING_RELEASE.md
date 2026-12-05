# AM NOVARA — Mega Stage 6: Dataset Closure, Training & Release

**Started:** 2026-12-05  
**Repository:** `mukadamayyan04-afk/-AM-AI`  
**Purpose:** One consolidated stage containing every currently known unfinished task. This stage supersedes the execution checklist in Mega Stage 5; Stage 5's kickoff record remains in the repository for history.

## Work packages

| WP | Pending work | Required completion evidence |
|---|---|---|
| 1 | Review all 314 near-duplicate candidates | Evidence-backed keep/drop decisions, reviewer/date/reason, zero unresolved pairs, full-split rerun |
| 2 | Obtain source rights clearance | Exact source/revision approvals with evidence URL, scope, attribution and explicit training permission |
| 3 | Finalize pretraining corpus | Approved-only corpus, immutable manifests/hashes, provenance/privacy/contamination and leakage audits |
| 4 | Provision training environment | Reproducible Python/PyTorch/CUDA setup, hardware preflight and pinned run config |
| 5 | Train NOVARA Base 42M | Actual checkpoint(s), logs, validation metrics, config/tokenizer identity and run hashes |
| 6 | Finalize SFT corpus | Exact source/revision approvals, privacy review and leakage-free train/validation manifests |
| 7 | Train SFT model | Actual SFT checkpoint, full validation results and run report |
| 8 | Evaluate and release | Same-benchmark baseline/SFT comparison, full tests, integrity/security checks and release manifest |

## Independence and non-negotiable gates

- NOVARA remains independent of AM HAIRA. Do not reuse HAIRA weights, tokenizer/vocabulary, checkpoints, optimizer state, corpora, tokenized data or derived artifacts.
- Do not fabricate rights approvals, human review, training runs, metrics or checkpoints.
- A dataset-card license label alone is not enough. If source-owner permission or underlying rights cannot be established, exclude that source and replace it with appropriately cleared material.
- A similarity score alone cannot justify deleting a record. Preserve semantic distinctions and word boundaries; ambiguous language cases require qualified review.
- No 42M pretraining before dataset and rights gates pass. No SFT before an actual verified base checkpoint and approved SFT corpus exist.
- The 16-case reasoning benchmark is a starter regression suite, not proof of general reasoning capability.
- Do not claim completion until real training, evaluation and full verification evidence exist.

## Verified starting blockers

- Starting GitHub head: `48d912cc3f2aaea02c387d80b13f9c9b8cd0647a` (Mega Stage 5 kickoff).
- Full-split audit surfaced 314 unresolved candidate pairs: 297 train/train, 16 train/validation, 1 validation/validation.
- Pretraining rights register: 0 approvals.
- SFT rights register: 0 approvals.
- No verified 42M base checkpoint or SFT checkpoint exists in the tracked repository.
- Prior ProductOS sandbox did not have CUDA/PyTorch and pytest availability was incomplete; recheck in the actual training environment before scheduling jobs.

## Work started in this stage

Created `docs/reports/indiccorp_near_duplicate_review_register.json` from the redacted 314-pair audit register. It binds every pair to the pinned dataset revision and train/validation hashes, and initializes every status as `unresolved`. No pair has been auto-classified or deleted. The register is a tracking artifact only: source text/context must be reacquired from the pinned dataset before defensible adjudication.

## Execution order

1. Reacquire the exact pinned source artifacts and source metadata; review candidate pairs with qualified language/context review.
2. Record decisions in the review register and rerun the full-split audit.
3. Resolve source-owner rights and create exact-revision approval evidence; exclude anything uncleared.
4. Build and freeze the approved pretraining corpus, then rerun every data gate.
5. Provision CUDA/PyTorch, run preflight and train the 42M base model.
6. Approve and freeze SFT data, then run SFT.
7. Run real checkpoint evaluations, baseline-vs-SFT comparison, full test suite and release audit.

## Completion checklist

- [ ] 314/314 near-duplicate candidates reviewed; 0 unresolved
- [ ] Pretraining source approvals validated
- [ ] SFT source approvals validated
- [ ] Approved pretraining corpus frozen and all audits pass
- [ ] CUDA/PyTorch training environment verified
- [ ] Actual NOVARA 42M base checkpoint trained and integrity-checked
- [ ] Approved SFT corpus frozen; encoded split leakage gate passes
- [ ] Actual SFT checkpoint trained and integrity-checked
- [ ] Real baseline-vs-SFT evaluation report generated
- [ ] Full test suite and final release audit pass

**Status: IN PROGRESS.** Only the stage plan and candidate review register are initialized. Rights clearance, dataset adjudication, training and evaluation remain pending.

## WP1 execution update — 2026-12-05

### Exact-source reacquisition and reproducibility

- Reacquired the bounded IndicCorp v2 sample from immutable revision `2d7285e6ce14fdb3fb2449c9f89427b9f582ac3f`.
- Intake reproduced 275,089 raw records and 226,331,762 UTF-8 text bytes.
- Reproduced the original prepared train/validation hashes, then applied the previously recorded one Assamese UI-variant decision and nine formatting/navigation decisions.
- Reviewed train: **275,891** records, SHA-256 `b7b5facdb6239d86245bdbffb805ff3349ba686a5117361ddc4094318fbd30d3`.
- Validation: **5,591** records, SHA-256 `4c6a63d5661c895754d65356396af951afec4766ac0c57e623d814d5fc918ab5`.
- Fresh full-split scan fingerprinted **281,482** records and reproduced **314** candidates: 297 train/train, 16 train/validation, 1 validation/validation.
- Exact cross-split duplicates: 0; cross-split group overlap: 0; missing provenance: 0. Audit `passed=true` covers exact/group/provenance integrity only, not near-duplicate clearance.
- Full audit output SHA-256: `5274642c3f7bccdb637a94ad6869172aaa221ea7d5d6facdfe7e74696396e12e`.

### AI-assisted full-text triage

All 314 pairs were joined to complete prepared records by SHA-256 and compared using Unicode-aware full-text diffs.

| Advisory classification | Count | Treatment |
|---|---:|---|
| Distinct factual/content differences | 309 | Retain both; differences include values, locations, facilities, attributes or clauses |
| Likely navigation-prefix duplicate | 1 | Gujarati “read more” prefix candidate; await reviewer sign-off |
| Requires native-language review | 4 | Marathi 1, Punjabi 1, Telugu 2; retain both |
| **Total** | **314** | No candidate auto-deleted |

The diff scan's broad categories were 34 numeric-value differences, 134 multiple-token differences, 87 few-token differences and 59 single-token/word-boundary differences. These categories are evidence of text changes, not a proof that every pair is semantically independent. The four held pairs and one navigation-prefix candidate are explicitly identified in the machine-readable register.

This is AI-assisted triage, **not qualified native-human sign-off**. No records were deleted during this triage. Punjabi and Telugu word-boundary cases remain held; Marathi tense wording and Telugu additive-particle differences are not silently normalized away.

### Current hard blockers

- Pretraining rights approvals: **0**.
- SFT rights approvals: **0**.
- ProductOS sandbox: Python 3.11 (latest available patch; exact patch recorded in CI logs); `pytest`, `numpy` and `torch` are not installed.
- CUDA training is unavailable in this sandbox; no training was attempted and no checkpoint/metric is claimed.
- Full candidate adjudication still requires qualified human sign-off; the queue is not cleared.
- Reacquired raw/prepared dataset and full-text audit remain quarantined in the ProductOS workspace under `/tmp`; no raw dataset text was committed to the public GitHub repository.

### Verification and next action

- Intake completed successfully against the pinned revision.
- Full-split audit completed successfully; hashes and counts were checked after completion.
- The pytest suite could not be run because pytest is absent. No full-suite pass is claimed.
- Next: obtain qualified reviewer sign-off for the four held pairs and the Gujarati navigation-prefix recommendation, then sign the 309 distinct-content dispositions. Only after every candidate decision is signed may the pretraining data gate be reconsidered.

**WP1 status: AI-assisted triage completed; human adjudication pending.**  
**Mega Stage 6 status: IN PROGRESS — rights, training, SFT and release gates remain blocked.**

## WP4 progress — reproducible CPU CI harness

- Added `requirements-ci.txt` with pinned CPU-only PyTorch 2.6.0, NumPy 2.2.6 and pytest 8.3.5.
- Added `.github/workflows/novara-tests.yml` for Python 3.11 (latest available patch; exact patch recorded in CI logs). It installs the pinned CPU environment, records runtime versions/CUDA availability, compiles source and tests, and runs the complete pytest suite on pushes, pull requests and manual dispatch.
- This is a reproducible **CPU verification** harness only. It does not provision a CUDA GPU, approve data rights, bypass dataset gates, or authorize 42M training.
- Workflow execution result is pending; no CI pass is claimed until GitHub Actions reports success.
- ProductOS remote sandbox execution is currently unavailable because its cycle credits are exhausted. GitHub repository updates remain available; no further shell tests were run in this turn.

**WP4 status: CI recipe committed; execution and production GPU environment remain pending.**
