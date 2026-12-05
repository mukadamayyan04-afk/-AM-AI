# AM NOVARA — Mega Stage 1, Combined Work Package 7+8

## WP 7 — Supervised fine-tuning hardening
- Validates SFT JSONL rows, aligned input/label lengths, token IDs and at least one supervised target.
- Supports gradient accumulation, configurable gradient clipping and separate evaluation/save intervals.
- Runs held-out validation loss and perplexity at configured intervals.
- Saves best and latest checkpoints with tokenizer identity, optimizer state, global step and validation loss.
- Resume now fails closed if the active tokenizer differs from the checkpoint tokenizer.
- Retains assistant-only target masking from the SFT formatter.

Run only after preparing and reviewing approved train and validation datasets:

```bash
python -m novara.training.sft \
  --config configs/novara-base-42m.json \
  --train-jsonl data/encoded/sft-train.jsonl \
  --eval-jsonl data/encoded/sft-train.validation.jsonl \
  --tokenizer tokenizers/novara_native_32k.json \
  --output-dir runs/novara-sft --max-steps 500 \
  --batch-size 4 --grad-accum 4 --eval-interval 50 --save-interval 50 \
  --require-cuda
```

## WP 8 — Reasoning evaluation harness
- Adds per-category pass rates, expected-string checks and forbidden-string regression checks.
- Validates case schema and prompt size; caps saved outputs.
- Supports a standalone JSONL benchmark set through `load_cases` and `evaluate_responses`.
- Measures observable final-answer behavior only; it does not solicit or score hidden chain-of-thought.

The benchmark set must remain separate from training and SFT data. Use carefully authored, independently checked cases covering arithmetic, multi-step word problems, code reasoning, instruction following, uncertainty/calibration and safe handling. String-match scores are narrow regression signals, not proof of general reasoning or safety.

## Validation and limitations
- Unit tests added for checkpoint tokenizer identity, SFT loss/validation flow and reasoning harness category/forbidden checks.
- ProductOS sandbox lacks pytest and PyTorch, so runtime tests and model training cannot be executed here.
- No production instruction corpus or real base checkpoint was supplied; no SFT checkpoint, reasoning score or capability improvement is claimed.
- A verified GPU, reviewed datasets, held-out benchmark and actual training run remain required.


## Subsequent runtime re-verification (2026-12-05)

The earlier limitation above described the environment at implementation time. A later isolated Python 3.11 environment installed CPU PyTorch 2.15.0, NumPy 2.4.6 and pytest 9.2.0; the complete repository test suite then passed **65/65**. This validates unit/smoke behavior on CPU, not CUDA training or model capability.