> **Superseded for execution:** The complete remaining model-readiness scope is now consolidated into [Mega Stage 7 — Model Ready](MEGA_STAGE_7_MODEL_READY.md). Stage 6 is retained as historical engineering and blocker evidence; do not treat it as a separate active stage.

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

## Consolidated seven-workstream execution update — 2026-12-05

The following engineering work has been committed. This is not a declaration that the external approvals or training outputs exist.

| Workstream | Engineering work delivered | Evidence / remaining blocker |
|---|---|---|
| WP1 — candidate review | Added `src/novara/data/review_signoff.py` and tests; documented required reviewer evidence in `docs/STAGE_6_REVIEWER_GUIDE.md`. | Register still has 0 final human adjudications; all 314 need qualified reviewer attestations. Validator checks structure, not reviewer identity or linguistic correctness. |
| WP2 — rights clearance | Added exact source + immutable revision pretraining-rights admission in `src/novara/data/pretraining_rights.py`; pretraining launcher now enforces it. | Both rights registers still contain 0 approvals. No publisher/source-owner permissions were received or invented. |
| WP3 — pretraining corpus | Pretraining launcher now checks rights approvals in addition to manifest hashes, tokenizer identity, full-split duplicate/leakage audit and pilot-corpus restrictions. | No corpus admitted; IndicCorp v2 remains quarantined; 314 candidate decisions unresolved and source rights not cleared. |
| WP4 — environment | Added `Dockerfile.cuda`, `docs/STAGE_6_GPU_TRAINING.md` and opt-in self-hosted `NOVARA GPU preflight` workflow. CPU CI dependencies and test workflow are pinned. | Requires a trusted NVIDIA GPU host/driver and runner registration. No GPU preflight has run. |
| WP5 — base training | Existing 42M configuration and strict CUDA-required launcher retained; new rights gate is enforced before training. | No eligible corpus, no GPU evidence, no base checkpoint. Training was not started. |
| WP6 — SFT corpus | Existing SFT manifest, per-record rights, privacy and encoded train/validation leakage gates retained; approval register JSON normalized for strict parsing. | SFT approvals remain 0; no approved SFT corpus exists. |
| WP7 — SFT training | Existing trainer requires a real base checkpoint and approved SFT admission; CI regression test message corrected. | Blocked by missing base checkpoint and approved SFT data. No SFT run or checkpoint exists. |
| WP8 — evaluation/release | Added `src/novara/evaluation/release_gate.py` and tests plus `docs/STAGE_6_RELEASE_GATE.md`; requires matching baseline/SFT benchmark and checkpoint hashes, passing full-suite evidence and data gates. | No trained checkpoints or evaluation reports exist, so no release manifest can pass yet. |

### CI findings and repair

- A full GitHub Actions run executed the test suite: **102 passed, 5 failed**.
- Three failures were caused by JSON documents carrying a leading filename comment, making them invalid JSON. Removed those comment headers from the rights registers, source manifest and reviewed manual-review JSON.
- One SFT governance test expected the diagnostic phrase `lack exact approved`; aligned the error message with the intended fail-closed diagnostic.
- A fresh workflow run was queued after these fixes. Its result must be checked before claiming the suite passes.
- Earlier successful compile step and dependency installation do not substitute for a passing test suite.

### Current verified external blockers

- Qualified human review: 0/314 signed decisions.
- Pretraining source approvals: 0.
- SFT source approvals: 0.
- GPU preflight: not run; self-hosted GPU runner not yet available.
- NOVARA Base 42M checkpoint: none.
- SFT checkpoint: none.
- Final release: blocked by the above.

**Current status: engineering gates and tooling implemented; external review, legal permissions, GPU execution, model training and release remain incomplete.**

## Further combined execution — production data gates, training evidence and release hardening

### WP3 — production corpus finalization tooling
- Added `src/novara/data/finalize_corpus.py`. It requires a prepared schema-v3 manifest, exact split hashes, all 314 qualified human review attestations, exact-revision publisher/source-owner approvals, and a fresh full-split audit with zero unresolved near-duplicate candidates before writing a production-classified manifest.
- Updated `src/novara/training/pretrain.py` to require an explicit `corpus_classification`. A production corpus must carry `finalization_status=approved`; a pilot corpus is rejected unless the explicit pilot override is passed. Unclassified prepared manifests cannot enter training.
- Updated `src/novara/data/build_stage2_final_corpus.py`: exact-normalized duplicate groups are now queued for human review and **all original candidate rows are preserved**. The builder no longer silently drops the first/other rows based on normalization.
- Added regression coverage for preserved duplicate candidates, corpus finalization blockers and production/pilot admission.
- The production manifest is not generated now because both human review and rights gates are still empty. This is intentional fail-closed behavior.

### WP4 — training environment and CI evidence
- Added CUDA container and opt-in self-hosted GPU preflight workflow. A real GPU runner and host driver are still required.
- CI now pins machine-readable pytest reporting dependencies and uploads `pytest-report.json` as an artifact even when tests fail.
- The latest full test workflow is running at the time of this documentation update; its result must be checked before claiming a pass.

### WP5 — base-model run integrity
- Base trainer now rejects non-finite gradient norms before optimizer updates.
- Pretraining run summary now records SHA-256 hashes for both `latest.pt` and `best.pt`, and refuses to report completion if either checkpoint is missing.
- Actual 42M training has not run: no production corpus has passed WP1/WP2 gates and no GPU preflight has passed.

### WP6–7 — SFT data and training evidence
- Existing SFT formatter preserves assistant-only target masking, source/revision/license provenance and disjoint train/validation admission.
- SFT run report now includes explicit completion status and the exact SFT checkpoint SHA-256.
- No approved SFT source register or real base checkpoint exists; SFT training has not run.

### WP8 — release evidence
- Release validator now requires a machine-readable full-suite report with zero failing tests.
- It binds baseline and SFT evaluation reports to the exact checkpoint hashes and same benchmark/case identity.
- It also verifies base and SFT training-run reports identify the exact released checkpoints and that SFT records the exact base checkpoint it was trained from.
- No release manifest can pass until the real checkpoints, training reports, evaluations, data approvals and clean full-suite report exist.

### Current honest status
- Engineering tooling for corpus finalization, GPU preflight, base/SFT run evidence and release validation is committed.
- Human review decisions: 0/314.
- Pretraining rights approvals: 0.
- SFT rights approvals: 0.
- Production corpus manifest: not created; correctly blocked.
- GPU preflight: not run.
- Base checkpoint: none.
- SFT checkpoint: none.
- Full CI: latest run pending at the time of this update.

## Verified CPU CI result — 2026-12-05

- GitHub Actions run: [47495062340](https://github.com/mukadamayyan04-afk/-AM-AI/actions/runs/47495062340)
- Commit tested: `64ab628af22c50663a7892f4df5a2af88d99447b`
- Python: 3.11.18
- PyTorch: 2.6.0+cpu
- NumPy: 2.2.6
- CUDA available: false (CPU test job)
- `compileall`: passed
- Full pytest suite: **122 passed, 0 failed**
- Machine-readable pytest report artifact uploaded (artifact ID `15922535732`).

This verifies the CPU test suite only. It is not a GPU preflight, base-model training run, SFT run, or model-quality result.


## Release-gate consistency hardening — 2026-12-05

- Tightened `src/novara/evaluation/release_gate.py` so a full-suite report must account for every test exactly: passed + failed + skipped must equal total, with zero failures.
- Baseline and SFT evaluation reports are now passed through the canonical reasoning-report validator before release checks, including schema, benchmark hash, counts, pass-rate, category totals and case-ID integrity.
- Evaluation comparison now checks that both reports have the same declared total and that case-ID list lengths match that total.
- SFT training evidence must identify the exact base checkpoint included in the release manifest, not merely either checkpoint listed in the base run report.
- Added regression tests for incomplete test totals, inconsistent evaluation case counts and an SFT run tied to a different base checkpoint.
- Commits: `88d2414acfa82491f5a60e5b03527b6258322a39`, `5f787155b5693d150dda71d1b4c16ef3f43540f0`, `8a4957191874d1c2df5663a9014021ca21e7b3f7`.
- Latest CI run for these changes: [47503693484](https://github.com/mukadamayyan04-afk/-AM-AI/actions/runs/47503693484), pending at the time of this update. Do not claim these new tests pass until this run succeeds.
- Previous independently verified full CPU CI run: [47498561687](https://github.com/mukadamayyan04-afk/-AM-AI/actions/runs/47498561687), success. The latest code changes are not covered by that earlier run.

**WP8 status: release validator hardened; verification of newest changes pending. No release artifact exists.**


## Latest release-gate CI verification — 2026-12-05

- GitHub Actions run: [47503693484](https://github.com/mukadamayyan04-afk/-AM-AI/actions/runs/47503693484)
- Tested commit: `8a4957191874d1c2df5663a9014021ca21e7b3f7`
- Result: **success**
- Environment: Python 3.11.18, PyTorch 2.6.0+cpu, NumPy 2.2.6; CUDA unavailable in this CPU job.
- `compileall`: passed.
- Full pytest suite: **124 passed, 0 failed**.
- Machine-readable pytest report artifact ID: `15925498696`.
- The successful run includes the release-gate hardening and regression tests recorded above.
- A subsequent documentation-only commit records this result; no source code changed after the tested commit in that documentation update.

This is a verified CPU test result only. GPU preflight, publisher approvals, human review, base/SFT training and final release remain outstanding.


## Additional corpus-integrity hardening — 2026-12-05

- Production corpus finalization now rejects a train or validation split with zero records and confirms audited split counts exactly match the prepared manifest.
- Dataset audit now fails when exact duplicate rows occur within either individual split, not only when train/validation leakage is found. This closes a gap where the report could previously show within-split duplicates while still marking the audit as passed.
- Added regression coverage for empty production splits and exact duplicates within a single split.
- Commits: `05811ab48bebab78176a78c18097b11be420c3ea`, `4f6a9bc5c72ba5e2b023b6939f9d38d32ede17c7`, `31cc51b9138d82a03e9a7a64b03df750b2e9a894`, `e5a14a8fa63672d3a23dc606d7014cd49d58207b`.
- Prior release-gate CI: **124 passed, 0 failed** on commit `8a4957191874d1c2df5663a9014021ca21e7b3f7`.
- Latest CI for the additional corpus-integrity changes: [47503910050](https://github.com/mukadamayyan04-afk/-AM-AI/actions/runs/47503910050), pending at time of update.

These checks improve engineering integrity but do not substitute for the pending qualified human review, source-owner rights approvals or GPU training environment.

## Latest corpus-integrity CI verification — 2026-12-05

- GitHub Actions run: [47503997303](https://github.com/mukadamayyan04-afk/-AM-AI/actions/runs/47503997303)
- Tested commit: `0ac701c1aa6e995e2cf059c0ba273bdcf4cd7b14`.
- Result: **success**.
- Environment: Python 3.11.18, PyTorch 2.6.0+cpu, NumPy 2.2.6; CUDA unavailable in this CPU job.
- `compileall`: passed.
- Full pytest suite: **126 passed, 0 failed**.
- Machine-readable pytest report artifact ID: `15925454350`.
- This run verifies the corpus-integrity guards and the fixture correction for the empty-split tests. It is CPU CI evidence only, not a GPU preflight or model-training result.

### Current Stage 6 status after latest CI

- Engineering verification: **126/126 tests passing** on the latest committed code.
- WP1 human duplicate-review sign-offs: **0/314**; AI triage is advisory and no final human decisions are recorded.
- WP2 pretraining source rights approvals: **0**; SFT rights approvals: **0**.
- WP3 production corpus: **not finalized**; the fail-closed gate correctly blocks it.
- WP4 GPU environment: **not provisioned or verified**; no GPU preflight has run.
- WP5 base 42M training: **not started**; no base checkpoint or training metrics.
- WP6 SFT corpus: **not approved**.
- WP7 SFT training: **not started**; no SFT checkpoint.
- WP8 release: **blocked**; no real baseline/SFT evaluation pair or release manifest.

**Status: latest CPU engineering test suite is green; Stage 6 itself remains IN PROGRESS.** Human review, source-owner permissions and a verified GPU environment are external prerequisites, not tasks that can be truthfully marked complete by code changes alone.

## Latest review-register integrity CI verification — 2026-12-05

- Review sign-off now binds the review register to the exact corpus revision, train SHA-256, validation SHA-256 and full-audit candidate count.
- Each candidate must identify both splits and both record SHA-256 hashes; duplicate candidate pairs are rejected.
- Corpus finalization passes the prepared manifest's revision and split hashes into the sign-off validator.
- Initial CI exposed three test-fixture issues (missing pair identity fields and an assertion that called the validator before entering the expected exception block). These were corrected in commits `89cd36f1ed1bdacc8b3bfc697635d122a8e7ca7e` and `773ab17540570bb90d2b545c5961e6219bd8632a`.
- Latest CI: [47506513437](https://github.com/mukadamayyan04-afk/-AM-AI/actions/runs/47506513437)
- Tested commit: `773ab17540570bb90d2b545c5961e6219bd8632a`.
- Result: **success**; Python 3.11.18, CPU PyTorch 2.6.0, NumPy 2.2.6; compileall passed; full pytest suite **127 passed, 0 failed**.
- This confirms engineering tests only. It does not authenticate reviewer qualifications or evidence URLs, grant legal rights, verify GPU training, or produce trained model weights.

### Readiness decision

**AM NOVARA is not yet a trained, ready-to-use independent language model.** The repository contains its architecture, native tokenizer, data/training pipelines, inference runtime, API/UI foundations, governance checks and release validator. The 42M model has not been trained; the earlier 2.43M CPU pilot was explicitly low quality and generated incoherent text. No verified base checkpoint or SFT checkpoint is available.

Remaining release blockers:
1. Qualified human adjudication and evidence for all 314 duplicate candidates.
2. Exact-revision publisher/source-owner training permission; current pretraining and SFT approval registers both contain zero approvals.
3. Approved, finalized production corpus with reproducible hashes and audits.
4. Provisioned and verified CUDA GPU training environment.
5. Actual 42M pretraining, then approved SFT training.
6. Real checkpoint evaluation, final security/integrity checks and release manifest.

A front-end or API wrapper around another provider could be shipped sooner, but that would not be the independently trained AM NOVARA model and must be labeled as a hosted-provider mode rather than NOVARA weights.

**Current state: code and tests verified; model training and release blocked.**
