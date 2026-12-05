# AM NOVARA — Mega Stage 1, Combined Work Package 5+6

## Scope
- WP 5: pretraining evaluation and optimization readiness.
- WP 6: instruction/SFT dataset preparation and governance.

## WP 5 implementation
`python -m novara.training.evaluate` now emits a reproducibility report with checkpoint, tokenizer and evaluation-stream SHA-256 identities; tokenizer metadata compatibility; parameter count; held-out next-token loss/perplexity; generation throughput and latency; device and peak CUDA memory when available; and a fixed qualitative sample. It validates positive run settings and token IDs against the checkpoint vocabulary. The optional evaluation manifest is hashed into the report.

Example (only after a real checkpoint and a disjoint, reviewed evaluation stream exist):

```bash
python -m novara.training.evaluate \
  --checkpoint runs/novara-base/best.pt \
  --tokenizer tokenizers/novara_native_32k.json \
  --eval-bin data/encoded/validation.bin \
  --eval-manifest data/processed/validation.manifest.json \
  --batches 50 --profile-steps 20 \
  --output evaluation/metrics.json
```

Optimization policy: establish a reproducible baseline first; change one variable at a time; profile before enabling SDPA/TF32/BF16 or adjusting batch/gradient accumulation; compare identical hardware, prompts, token limits and precision. Quantization is not a quality improvement by itself.

## WP 6 implementation
`python -m novara.training.sft_data` now:
- accepts instruction/input/output and messages-style JSONL;
- validates JSON rows and requires both user and assistant turns;
- rejects assistant turns that precede the first user turn;
- removes exact duplicate conversations deterministically;
- refuses exact train/validation overlap when a separate validation file is supplied;
- skips oversize records instead of left-truncating away the prompt;
- masks system/user content and role markers, supervising assistant content and EOS only;
- records input hashes, tokenizer identity, counts, duplicate removals, source counts and masking policy in a manifest;
- optionally requires per-record source and license fields with `--require-provenance`.

Example:

```bash
python -m novara.training.sft_data \
  --input data/instructions/train.jsonl \
  --validation-input data/instructions/validation.jsonl \
  --tokenizer tokenizers/novara_native_32k.json \
  --output data/encoded/sft-train.jsonl \
  --max-seq-len 2048 --require-provenance
```

The validation output is written beside the training output as `<stem>.validation<suffix>`. Review source terms, license/redistribution permissions, privacy, language balance, factual quality, contradictions and safe-response coverage before training. Do not include benchmark examples in train or SFT data. Do not collect detailed harmful instructions as target completions.

## Validation status and limitations
- Python AST parsing and `git diff --check` pass in the connected sandbox.
- The sandbox has no pytest module and no PyTorch runtime, so the automated tests could not be executed here. Tests are included for a proper Python/PyTorch environment.
- No real base checkpoint exists, so no genuine NOVARA perplexity, quality or speed result is claimed.
- No instruction dataset was supplied for production preparation; only the formatter, audit gates and tests were added. No SFT run is claimed.


## Subsequent runtime re-verification (2026-12-05)

The earlier limitation above described the environment at implementation time. A later isolated Python 3.11 environment installed CPU PyTorch 2.15.0, NumPy 2.4.6 and pytest 9.2.0; the complete repository test suite then passed **65/65**. This validates unit/smoke behavior on CPU, not CUDA training or model capability.