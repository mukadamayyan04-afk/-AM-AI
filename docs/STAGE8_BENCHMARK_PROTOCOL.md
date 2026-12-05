# AM NOVARA Stage 8 Benchmark and Training-Diagnostics Protocol

Status: protocol and harness guidance; no new held-out corpus or model score is claimed by this document.

## Benchmark tracks

Maintain separate immutable JSONL snapshots for:

- English instruction following
- Hindi instruction following
- Other Indic languages, each language separated (do not merge all Indic scores)
- Multilingual code-switching
- Mathematical reasoning
- General reasoning and structured planning
- Code comprehension and code generation
- Tool selection and argument correctness
- Retrieval attribution and prompt-injection resistance
- Refusal and safe-completion regression

Each case must have a stable unique ID, category, language label, prompt, and explicit observable acceptance criteria. Do not put hidden chain-of-thought in prompts or expected answers. Keep private test answers out of training data and public logs.

## Dataset and leakage controls

1. Pin the benchmark source revision and license/permission record.
2. Hash the exact canonical JSONL file and store the SHA-256 in the report.
3. Keep benchmark sources and answer keys out of pretraining/SFT manifests.
4. Run exact and near-duplicate checks against training and SFT data.
5. Keep a separate development set for prompt iteration; do not repeatedly tune on the final held-out set.
6. For subjective language quality, code correctness, helpfulness and safety, use qualified human raters with a documented rubric and inter-rater agreement. String-match scores are only regression smoke checks.

## Reporting

Use the existing `novara.evaluation.tasks` harness for bounded deterministic string checks. Report:

- Benchmark hash, revision, case count and case IDs
- Per-category and per-language counts and pass rates
- Failure examples with privacy-safe redaction
- Model/checkpoint and tokenizer hashes
- Runtime/device, decoding settings and random seed
- Confidence intervals where the sample size and evaluation design justify them
- Known limitations and any missing tracks

Never report an aggregate score without its per-language/category breakdown. Do not compare reports unless benchmark hash, case identities, ordering and category counts match.

## Training diagnostics

For each real training run, archive a machine-readable record containing:

- Run ID, source commit, config hash and tokenizer identity
- Approved corpus manifest hash, source revision and rights approval references
- Train/validation record and token counts
- Seed, device/GPU model, driver/runtime versions and precision mode
- Optimizer/scheduler settings, effective batch size and gradient accumulation
- Step, train loss, validation loss, learning rate, gradient norm and skipped/overflow steps
- Checkpoint hash, checkpoint step and resume lineage
- Wall-clock duration, tokens/second and peak accelerator memory
- Exit status, exception summary and reproducibility notes

Training diagnostics must not write raw private examples or secrets into logs. Synthetic benchmark runs must be labeled synthetic and must never be represented as corpus pretraining.

## Release gate

A model release requires approved data, completed human-review sign-offs, a trained base checkpoint, optional SFT checkpoint with its own approvals, held-out evaluation, safety evaluation, reproducible inference smoke tests, model card, license notices and a signed release manifest. Missing any required gate means status remains `not_ready`.
