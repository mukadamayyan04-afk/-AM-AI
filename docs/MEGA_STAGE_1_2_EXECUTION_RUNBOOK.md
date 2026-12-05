# AM NOVARA — Combined Mega Stage 1 + 2 Execution Runbook

**Date:** 2026-12-05  
**Purpose:** Track the remaining dataset, pretraining, SFT, evaluation and release work without treating technical checks as legal or human approval.

## Verified starting state

- Model configuration: 41,689,600 parameters; native tokenizer identity is recorded in `docs/reports/novara_42m_pretraining_readiness.json`.
- A prior Colab T4 smoke test performed a synthetic forward/backward step and checkpoint save/load. This is not a pretraining run.
- The readiness report in the repository is stale: it records CPU-only hardware, `pilot_corpus_override=true`, and `training_started=false`. Do not use it as current GPU evidence.
- `data/rights_approvals.json`: zero approvals.
- `data/sft_rights_approvals.json`: zero approvals.
- Near-duplicate register: 314 candidates, all unresolved; AI triage is advisory only.
- The checked-out Colab runtime had no raw, processed, encoded or run directories before repository re-clone.
- Existing source-rights review holds IndicCorp v2 pending written, revision-specific clarification; Simple-Stories also remains held pending exact-revision and provenance verification.
- The previous bounded corpus is quarantined; it is not an approved production corpus.

## Mega Stage 1 — dataset and base pretraining

### 1. Source acquisition and rights

For every source, preserve:
- exact immutable revision and source component;
- publisher license statement and archived evidence URL;
- underlying-content provenance and source exclusions;
- training/weight-distribution permission scope;
- attribution and notice obligations;
- reviewer identity, review date and evidence.

Only create an approval entry after a qualified reviewer verifies the evidence. A dataset-card label alone is not sufficient where underlying text rights are uncertain. Keep unresolved sources out of the admitted corpus.

### 2. Near-duplicate adjudication

The register at `docs/reports/indiccorp_near_duplicate_review_register.json` is bound to the dataset revision and train/validation hashes recorded in that file.

For each of the 314 entries, a qualified reviewer must inspect both complete source records and record:
- `decision`: retain_both, drop_a, or drop_b (or the supported project schema);
- a concise evidence-based `reason`;
- reviewer identity and review date;
- exact source hashes/corpus revision.

Do not bulk-convert AI recommendations into human decisions. The four native-language cases require a reviewer competent in the relevant language. The likely navigation-prefix case still requires confirmation. Any dataset change requires a new audit and a new hash-bound review register.

### 3. Corpus freeze and pretraining

After rights and duplicate gates pass:
1. Reacquire the exact approved source revisions.
2. Build an approved-only corpus; quarantine held sources.
3. Generate schema-v3 manifest, train/validation JSONL and SHA-256 values.
4. Run the full, unsampled near-duplicate audit and split/provenance checks.
5. Confirm tokenizer identity and CUDA preflight in the actual training runtime.
6. Run a short admitted training smoke run, then the planned base run with checkpoints, logs, validation metrics and resume evidence.

Do not use `--allow-pilot-corpus` as a production workaround. A pilot is clearly labelled experimental and cannot satisfy production readiness.

## Mega Stage 2 — SFT, evaluation and release

### 4. SFT data and admission

Use a separate instruction/response dataset with exact source revisions, provenance, privacy review and explicit SFT permission. Keep benchmark/evaluation records out of SFT. Populate `data/sft_rights_approvals.json` only after evidence review. Run the existing SFT governance admission against exact data hashes, tokenizer identity and the actual base checkpoint.

### 5. Fine-tuning and evaluation

Train SFT only from the admitted base checkpoint. Preserve the base checkpoint hash, SFT data/approval hashes, optimizer/run report and final checkpoint hash. Evaluate base and SFT checkpoints on the same fixed benchmark and ordered case IDs. Report measured results and limitations; do not infer broad capability from a small smoke suite.

### 6. Release

Run the complete test suite, security/integrity checks, checkpoint load/inference smoke test and release-gate validator. Publish weights as controlled release artifacts, not Git commits. The release manifest must point to real files with matching SHA-256 hashes and include base/SFT run reports, evaluations and explicit data-gate evidence.

## Current blockers — do not mark complete until evidence exists

| Gate | Current state | Required external evidence |
|---|---|---|
| Pretraining rights | Blocked | Written source-owner clarification / qualified rights review |
| 314 duplicate decisions | 0/314 | Human review of complete source text, hash-bound attestations |
| Production corpus | Not frozen | Approved-only data, manifest and full audit |
| Base pretraining | Not started | Approved corpus + verified GPU run |
| SFT rights/data | 0 approvals | Approved instruction data and admission report |
| SFT training | Not started | Actual base checkpoint + admitted SFT corpus |
| Final evaluation | Not complete | Base/SFT reports on same benchmark |
| Release | Not complete | Validated manifest, tests and inference package |

## Colab: compact environment verification

From the cloned repository root, run:

```bash
python -m novara.readiness --output artifacts/model-readiness.json
PYTHONPATH=src python -m novara.training.preflight
```

These are diagnostics only. They do not create rights approvals, reviewer attestations, a production corpus or training checkpoints.

## Completion policy

A work item is complete only when its artifact exists, is tied to the exact data/model hashes, and passes its validator. If a gate requires publisher permission or qualified human judgment, report it as blocked rather than manufacturing completion.
