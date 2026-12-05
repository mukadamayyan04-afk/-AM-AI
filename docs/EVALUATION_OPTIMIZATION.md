# Stage 6 — Evaluation and optimization

Measure held-out next-token cross-entropy/perplexity, parameter count, device, generation tokens/second, per-run latency, peak CUDA allocation where available, and a fixed sample output. A fluent sample alone is not a benchmark.

Run after a real base checkpoint exists:

    python -m novara.training.evaluate --checkpoint runs/novara-base/best.pt --tokenizer artifacts/novara-bpe.json --eval-bin data/encoded/validation.bin --batches 50 --profile-steps 20 --output evaluation/metrics.json

Use a separate source-reviewed evaluation corpus. Keep benchmark data out of training and SFT data. Compare runs with identical prompts, token limits, hardware, precision, and batch settings. Record commit, checkpoint hash, tokenizer hash, dataset manifest, and environment before claiming a gain.

Optimization order: establish baseline; profile bottlenecks; test SDPA/TF32 and supported BF16; adjust batch/gradient accumulation to fit memory; benchmark inference separately. Do not change architecture and training recipe simultaneously. Quantization/export is a measured deployment optimization, not a substitute for model quality.

# Stage 7 — Instruction fine-tuning and alignment

Input JSONL accepts either {"instruction":"...","input":"...","output":"..."} or {"messages":[{"role":"user","content":"..."},{"role":"assistant","content":"..."}]}. Each record needs a user prompt and assistant response. The formatter inserts NOVARA's own BOS, USER, ASSISTANT, and EOS tokens. Loss is masked on the prompt and applied only to assistant response tokens.

    python -m novara.training.sft_data --input data/instructions/train.jsonl --tokenizer artifacts/novara-bpe.json --output data/encoded/sft-train.jsonl
    python -m novara.training.sft --config configs/novara-base.json --train-jsonl data/encoded/sft-train.jsonl --tokenizer artifacts/novara-bpe.json --output-dir runs/novara-sft --max-steps 500 --batch-size 4

Create a separate validation JSONL from disjoint, permission-cleared examples and pass --eval-jsonl. Review instruction data for provenance, quality, duplicates, personal data, harmful requests, and contradictory answers. Preserve a held-out benchmark never used for tuning. This stage implements supervised instruction tuning; it does not claim RLHF, DPO, constitutional alignment, or guaranteed safety. Human review and adversarial safety evaluation remain required before release.

## Current prerequisite status

Code is implemented and tested with synthetic temporary fixtures only. No licensed base-model pretraining corpus has yet been imported, the final tokenizer has not been trained, and no real base checkpoint exists. Stage 6 cannot yet report genuine NOVARA quality/performance, and Stage 7 cannot yet tune the real model. Do not run long training against test fixtures or misrepresent smoke tests as model results.