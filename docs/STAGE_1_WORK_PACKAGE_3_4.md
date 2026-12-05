# AM NOVARA — Mega Stage 1, Combined Work Package 3+4

## Scope
This combines the former:
- WP 3 / original Stage 5: pretraining pipeline validation.
- WP 4 / original Stage 6: foundation-model pretraining.

## Implemented
- Added a fail-closed pretraining entry point: `python -m novara.training.pretrain`.
- Verifies schema-v3 dataset manifests, exact train/validation SHA-256 hashes and non-empty split counts.
- Runs the existing exact-duplicate, group-leakage and provenance audit before training.
- Verifies the native tokenizer's SHA-256 identity, exact vocabulary size and canonical special-token IDs against the model config.
- Captures hardware/runtime preflight and refuses CPU fallback for the 42M run by default.
- Encodes the verified splits to uint32 token streams, then invokes the existing resumable AdamW pretraining engine.
- Adds an explicit `--allow-pilot-corpus` acknowledgement because the currently imported datasets are bounded samples with source-level rights/coverage caveats.
- Adds `--allow-cpu-smoke` only for reduced configs below 10M parameters; it cannot enable CPU training of the 42M model.
- Supports `--validate-only` to inspect gates without starting training.

## Validation
- Automated tests cover dataset-manifest hash acceptance and tamper rejection.
- Existing training tests cover one-step CPU training, checkpoint save/resume, and generation on a tiny config.
- A successful smoke test is pipeline evidence only, not evidence of language competence.

## Current blockers — not claimed complete
- The connected ProductOS sandbox is CPU-only; no verified CUDA accelerator is attached to this project.
- Current IndicCorp and Simple-Stories imports are bounded pilot samples, not a sufficiently broad and source-rights-reviewed foundation-model corpus.
- Therefore no 42M full pretraining run, useful checkpoint, convergence result or capable LLM is claimed.
- A real run requires a verified GPU environment, a larger reviewed corpus, and an explicit pilot/corpus suitability decision.