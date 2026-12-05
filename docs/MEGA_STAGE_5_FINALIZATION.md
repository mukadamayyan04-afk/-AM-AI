# AM NOVARA — Mega Stage 5: Finalization & Model Training

**Started:** 2026-12-05  
**Target repository:** `mukadamayyan04-afk/-AM-AI`  
**Stage objective:** Close the dataset, rights, training, SFT, evaluation and release gates for the independent AM NOVARA model.

## Independence and release policy

AM NOVARA remains independent of AM HAIRA. Do not reuse HAIRA weights, tokenizer/vocabulary, checkpoints, optimizer state, tokenized data, corpora or derived artifacts.

This stage is not complete merely because scripts or documentation exist. A trained checkpoint, its reproducible run metadata, approved data evidence, real evaluation and passing final tests are required. Never create or fabricate publisher approvals, training metrics, benchmark scores or checkpoint files.

## Stage 5 work packages

| WP | Work | Exit evidence |
|---|---|---|
| 1 | Complete manual review of every remaining near-duplicate candidate | Versioned decision register; zero unresolved candidates; full-split audit rerun |
| 2 | Complete source-owner/publisher rights review | Exact source + immutable revision approvals with evidence, attribution and scope |
| 3 | Finalize pretraining corpus | Approved-only train/validation manifests, hashes, provenance, privacy and contamination audits |
| 4 | Provision reproducible training environment | Pinned Python/PyTorch/CUDA environment, hardware report, deterministic run config |
| 5 | Train NOVARA Base 42M | Real best/latest checkpoints, logs, validation loss/perplexity, run summary and hashes |
| 6 | Finalize SFT corpus and approvals | Exact per-record source/revision/license approvals and leakage-free held-out split |
| 7 | Run supervised fine-tuning | Real SFT checkpoint, complete validation metrics and run report |
| 8 | Evaluate and release | Baseline-vs-SFT benchmark reports, full test suite, integrity/security checks and release manifest |

## Verified starting audit (repository head at stage start)

- Repository head: `455f2ae92c39f2c8d63315c39939d172afb652b6`.
- IndicCorp full-split duplicate register reports **314 unresolved candidate pairs**: 297 train/train, 16 train/validation and 1 validation/validation. Exact cross-split duplicate count is 0 and group leakage count is 0, but those checks do not clear the near-duplicate queue.
- `data/rights_approvals.json` contains **0** approvals.
- `data/sft_rights_approvals.json` contains **0** approvals.
- No verified NOVARA 42M base checkpoint or SFT checkpoint is present in the tracked repository.
- Stage 4's 16-case reasoning benchmark is a small regression smoke suite, not a validated measure of broad reasoning capability.
- The checkpoint evaluator calls the runtime with the correct constructor signature. Its actual checkpoint evaluation remains unexecuted because there is no trained checkpoint.
- Earlier Stage 4 report records that pytest was unavailable in its ProductOS sandbox. This stage must run the suite in a suitable environment and record the exact command and result.

## Hard gates

1. **Duplicate gate:** all 314 current candidates must receive evidence-backed keep/drop decisions. Similarity scores alone do not prove duplication. Preserve word boundaries and original record provenance.
2. **Rights gate:** no source enters pretraining or SFT without exact revision-specific evidence and the required explicit approval fields. A dataset-card license label alone is not sufficient.
3. **Data gate:** freeze train/validation manifests only after source approvals, privacy review, exact/group/near-duplicate checks and benchmark-contamination checks pass.
4. **Compute gate:** 42M training requires a suitable CUDA environment. The current project sandbox was previously observed as CPU-only; do not silently substitute CPU for the foundation-model run.
5. **Model gate:** no SFT until a real base checkpoint exists and its config/tokenizer identity is verified.
6. **Evaluation gate:** compare baseline and SFT checkpoints on the exact same immutable benchmark with reproducible decoding settings. Do not present the starter benchmark score as general intelligence.
7. **Release gate:** all tests, provenance, hashes, run reports and checkpoint integrity checks must pass. Keep large/private data and model artifacts out of Git unless explicitly intended and safe to publish.

## First execution sequence

1. Reacquire the exact pinned dataset artifacts and source-context needed to review the 314 candidates; the public redacted register contains hashes/metrics, not enough text context to make defensible decisions.
2. Obtain source-owner clarification/permission and perform per-source review. If permission cannot be established, exclude the source and build a different approved corpus.
3. Run the complete data admission pipeline in a controlled environment and freeze an approved corpus.
4. Provision CUDA/PyTorch and run preflight before any long training job.
5. Train, evaluate, fine-tune, compare and package only after their upstream gates pass.

## Current stage status

**IN PROGRESS — no model training is authorized yet.**

The repository audit has confirmed the first blockers, but the candidate source context, publisher permissions, approved corpus and CUDA training environment are not available in this stage-start workspace. No training or model-quality claim is made.

## Stage completion checklist

- [ ] All 314 duplicate candidates adjudicated and full-split audit clean
- [ ] Pretraining source approvals documented and validated
- [ ] SFT source approvals documented and validated
- [ ] Approved pretraining corpus frozen with hashes and manifests
- [ ] CUDA/PyTorch environment and hardware preflight recorded
- [ ] Actual 42M base training completed and checkpoint verified
- [ ] Approved SFT corpus frozen and leakage checks passed
- [ ] Actual SFT training completed and checkpoint verified
- [ ] Baseline-vs-SFT evaluation completed on fixed benchmark
- [ ] Full test suite and final release audit passed

