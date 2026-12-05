# AM NOVARA — Mega Stage 7: Model Ready

**Started:** 2026-12-05  
**Repository:** `mukadamayyan04-afk/-AM-AI`  
**Goal:** Complete every remaining prerequisite and produce a genuinely trained, evaluated, independently usable AM NOVARA model. This is one consolidated stage; no pending model-readiness work is split into parallel stage numbers.

## Scope and completion definition

The stage is complete only when NOVARA has:
1. A rights-cleared, privacy-reviewed, provenance-complete production pretraining corpus.
2. All 314 duplicate-candidate decisions signed by qualified reviewers and tied to the exact corpus revision/hashes.
3. A reproducible CUDA environment with a successful real GPU preflight.
4. An actually trained 42M base checkpoint, run report, logs and validation metrics.
5. An independently approved SFT corpus and a real SFT checkpoint.
6. Baseline-vs-SFT evaluation on the same benchmark and case identities.
7. A clean full test/security/integrity review and a valid release manifest with matching SHA-256 hashes.
8. A documented inference package that loads the released checkpoint and tokenizer.

A hosted API wrapper, a random checkpoint, a tiny pilot, or a model architecture alone does not satisfy this definition.

## Consolidated work packages

| WP | Work | Exit evidence | Current state |
|---|---|---|---|
| 1 | Human review of 314 near-duplicate candidates | 314/314 complete attestations; zero unresolved; exact-corpus-bound register | Pending — 0/314 |
| 2 | Pretraining rights clearance | Exact source/revision approvals, underlying rights review, permission, evidence, attribution and scope | Pending — 0 approvals |
| 3 | Final production corpus | Frozen approved-only train/validation data, manifest, hashes, privacy/contamination and full-split audits | Blocked by WP1–2 |
| 4 | GPU environment | Registered/controlled NVIDIA host, compatible driver/CUDA/PyTorch and successful preflight | Pending — no GPU runner verified |
| 5 | 42M base pretraining | Real run, checkpoints, logs, validation metrics, resume test and checkpoint hashes | Blocked by WP3–4 |
| 6 | SFT dataset and approvals | Approved exact-source/revision records, privacy checks, disjoint encoded splits and manifest | Pending — 0 approvals |
| 7 | SFT training | Real SFT run report and checkpoint tied to exact base checkpoint | Blocked by WP5–6 |
| 8 | Evaluation and release | Same-benchmark reports, full tests, security/integrity checks, release manifest and inference smoke test | Blocked by WP5–7 |

## Work started in Mega Stage 7

- Added `src/novara/readiness.py`, a read-only readiness snapshot CLI. It reports the human-review queue, rights-register record counts, production-manifest state, verified CUDA-device evidence and required artifact presence.
- Added `tests/test_stage7_readiness.py` to ensure empty approval registers, incomplete human review and a CUDA report with no device cannot be marked ready.
- CI now generates `artifacts/model-readiness.json` on each test run and uploads it alongside the machine-readable pytest report.
- Hardened the snapshot so SFT readiness requires an explicit successful SFT admission report, and release readiness requires the existing release validator to accept the complete manifest and hash/report evidence. Merely having a release-manifest file is not enough.
- The snapshot is deliberately not an approval engine: existing corpus, rights, training and release validators remain authoritative. It cannot authenticate people or legal permission.

Run the snapshot from the repository root:

```bash
python -m novara.readiness --output artifacts/model-readiness.json
```

Supply optional evidence paths as they become available:

```bash
python -m novara.readiness \
  --production-manifest path/to/production-manifest.json \
  --gpu-preflight-report path/to/gpu-preflight.json \
  --base-checkpoint path/to/base.pt \
  --sft-manifest path/to/sft-manifest.json \
  --sft-admission-report path/to/sft-admission.json \
  --sft-checkpoint path/to/sft.pt \
  --baseline-evaluation path/to/base-eval.json \
  --sft-evaluation path/to/sft-eval.json \
  --release-manifest path/to/release-manifest.json
```

## Execution order

1. Complete qualified human review and publisher/source-owner rights work in parallel.
2. Exclude any source that cannot be cleared; reacquire replacement data only with documented rights.
3. Freeze and audit the approved production corpus.
4. Provision and verify a real GPU environment.
5. Train NOVARA Base 42M and verify its checkpoint/run evidence.
6. Finalize and approve SFT data; train SFT against the exact base checkpoint.
7. Evaluate, harden, package and validate the release.

## Independence and safety rules

- Do not reuse AM HAIRA weights, vocabulary/tokenizer, checkpoints, optimizer state, corpora, token streams or derived artifacts.
- Never fabricate reviewer sign-offs, publisher permissions, GPU evidence, metrics, checkpoints or CI results.
- AI similarity triage is advisory; ambiguous language cases require qualified review.
- Keep raw datasets and model checkpoints out of Git. Use controlled artifact storage and publish only hashes/manifests where appropriate.
- No 42M pretraining before WP1–3 and WP4 gates pass. No SFT before an actual verified base checkpoint and approved SFT corpus exist.

## Initial verified state

- Human review: 0/314.
- Pretraining rights approvals: 0.
- SFT rights approvals: 0.
- Production corpus: not finalized.
- GPU preflight: not verified.
- 42M base checkpoint: absent.
- SFT checkpoint: absent.
- Final release: absent.
- Latest verified CPU CI: **129 passed, 0 failed** on commit `23f394b3fd9f22d9b50cabbf39cae25c13ea9ca1` (GitHub Actions run `47508210987`). The uploaded readiness snapshot confirms 0/314 human reviews, zero pretraining/SFT approval records, no approved production corpus, no verified CUDA device, no base/SFT checkpoints and no release manifest. This is a CPU test-suite result only, not a GPU or training result.

**Mega Stage 7 status: IN PROGRESS. Model is not ready until every exit criterion above is backed by real evidence.**
