# AM NOVARA — Mega Stage 4: SFT & Reasoning Evaluation

**Started:** 2026-12-05  
**Scope:** WP 7 — production SFT admission/training hardening; WP 8 — reproducible reasoning benchmark and comparison.  
**Independence:** This stage continues the independent AM NOVARA model. It must not reuse AM HAIRA weights, tokenizer, vocabulary, checkpoints, training data or derived artifacts.

## WP 7 — Supervised fine-tuning hardening

### Implemented

- SFT preparation manifest schema v4 records tokenizer identity, raw input hashes, encoded train/validation hashes, record counts and exact source/revision counts.
- With `--require-provenance`, every source row must carry `source_id`, immutable `source_revision` and `license`; those fields are preserved in encoded records so admission can check each row, not only an aggregate.
- New `src/novara/training/sft_governance.py` fails closed unless the exact train and validation files match their manifest hashes, tokenizer identity matches, record counts agree, and every encoded record maps to an exact source/revision approval.
- New `data/sft_rights_approvals.json` is intentionally empty. Each approval must explicitly record `approved_for_training`, reviewed underlying rights, SFT permission, privacy review, allowed license(s), HTTPS evidence, attribution, review scope and a valid ISO date.
- Production SFT requires a disjoint held-out validation split and a real base checkpoint. Base/resume checkpoints must match the active tokenizer identity and exact model config. Checkpoint metadata and final run report record base-checkpoint and data/approval hashes.
- SFT token IDs are range-checked against the model vocabulary; validation loss is weighted by supervised token count rather than averaging batch means.
- Random initialization and unreviewed data can only be enabled through explicit smoke-test overrides; those overrides mark the run as not admitted.

### Production command (only after all admission gates pass)

```bash
python -m novara.training.sft \
  --config configs/novara-base-42m.json \
  --base-checkpoint runs/novara-base/best.pt \
  --train-jsonl data/encoded/sft-train.jsonl \
  --eval-jsonl data/encoded/sft-train.validation.jsonl \
  --manifest data/encoded/sft-train.jsonl.manifest.json \
  --approvals data/sft_rights_approvals.json \
  --tokenizer tokenizers/novara_native_32k.json \
  --output-dir runs/novara-sft --max-steps 500 \
  --batch-size 4 --grad-accum 4 --eval-interval 50 --save-interval 50 \
  --require-cuda
```

## WP 8 — Reasoning benchmark integrity

- Evaluation cases require a meaningful expected or forbidden check; vacuous all-pass cases are rejected.
- Case IDs must be unique, prompts/checks are bounded, and responder failures, non-string outputs and empty outputs fail closed.
- Reports carry a deterministic benchmark SHA-256, per-category pass rates and bounded final-answer samples. Hidden chain-of-thought is neither requested nor scored.
- `compare_reports` refuses comparisons across different benchmark hashes or category sets and reports overall/category deltas for the same fixed benchmark.
- Reports are written atomically.

Example usage from Python:

```python
from novara.evaluation.tasks import load_cases, evaluate_responses, compare_reports
cases = load_cases("evaluation/reasoning.jsonl")
baseline = evaluate_responses(cases, baseline_responder)
candidate = evaluate_responses(cases, candidate_responder)
comparison = compare_reports(baseline, candidate)
```

The benchmark must remain separate from all pretraining/SFT data. It should include independently checked arithmetic, multi-step word problems, code reasoning, instruction following, uncertainty/calibration and safe handling. String-match metrics are regression signals only; they do not prove general reasoning, factuality or safety.

## Verification and blockers

- Python compilation for source and tests: passed.
- `git diff --check`: passed.
- Standard-library smoke checks: SFT admission (hashes, exact source/revision approval, license) passed; reasoning evaluation and same-benchmark comparison passed.
- Pytest could not run in this ProductOS sandbox (`pytest` is not installed). No full-suite pass is claimed.
- `data/sft_rights_approvals.json` currently has **zero** approvals. No production instruction corpus has been supplied or cleared.
- No verified 42M base checkpoint is available and the current sandbox is CPU-only. No real SFT training, checkpoint, reasoning score or capability improvement is claimed.

## Stage 4 exit criteria

1. A real 42M NOVARA base checkpoint with matching tokenizer/config and reproducible hash.
2. A reviewed SFT train/validation snapshot with complete per-record provenance and exact source/revision/license approvals.
3. A separate held-out reasoning benchmark with immutable hash and human-checked expected/forbidden criteria.
4. CUDA-backed SFT run with validation metrics, saved best/latest checkpoints and recorded hardware/hyperparameters.
5. Baseline-versus-SFT evaluation on the exact same benchmark snapshot, with no benchmark contamination.