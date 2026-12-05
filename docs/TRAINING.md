# AM NOVARA — Stage 4 and Stage 5

## Stage 4: pretraining
The training engine performs causal next-token prediction on packed NOVARA token streams. It supports:
- random fixed-length batches from memory-mapped uint32 files;
- AdamW, gradient accumulation and global gradient clipping;
- warmup + cosine learning-rate schedule;
- CUDA BF16/FP16 autocast when supported, otherwise full precision;
- periodic validation loss and token-throughput accounting.

Prepare the streams only after Stage 2/3 have produced an approved corpus and the final NOVARA tokenizer:

```bash
python -m novara.training.data --input data/processed/train.jsonl \
  --tokenizer artifacts/novara-bpe.json --output data/encoded/train.bin
python -m novara.training.data --input data/processed/validation.jsonl \
  --tokenizer artifacts/novara-bpe.json --output data/encoded/validation.bin
```

Start a short smoke run first:

```bash
python -m novara.training.engine --config configs/novara-base.json \
  --train-bin data/encoded/train.bin --val-bin data/encoded/validation.bin \
  --tokenizer artifacts/novara-bpe.json --output-dir runs/novara-base \
  --max-steps 10 --batch-size 1 --grad-accum 1 --eval-interval 5 --save-interval 5
```

For real training, tune batch size, accumulation, learning rate and sequence length to the verified GPU memory. The proposed base config is only an initial design; no throughput or convergence guarantee is implied.

## Stage 5: checkpoint, resume and evaluation
Every checkpoint includes model config/weights, optimizer, scheduler, AMP scaler, Python/NumPy/PyTorch RNG states, step, best validation loss and tokenizer reference. Writes are atomic. latest.pt supports resume; best.pt tracks lowest validation loss.

Resume:
```bash
python -m novara.training.engine --config configs/novara-base.json \
  --train-bin data/encoded/train.bin --val-bin data/encoded/validation.bin \
  --tokenizer artifacts/novara-bpe.json --output-dir runs/novara-base \
  --max-steps 1000 --resume runs/novara-base/latest.pt
```

Generate a qualitative sample:
```bash
python -m novara.training.generate --checkpoint runs/novara-base/best.pt \
  --tokenizer artifacts/novara-bpe.json --prompt "Namaste" --max-new-tokens 80
```

A smoke test only proves the pipeline runs. It does not prove language competence. Evaluate held-out loss/perplexity, language-balanced slices, repetition, instruction following, factuality and memorization before describing the model as capable.