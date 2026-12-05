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
