# AM NOVARA Base — Architecture v0.1

AM NOVARA is an independently initialized decoder-only Transformer foundation.

## Model configuration
- Vocabulary size: 32,000 (target; tokenizer is a separate future deliverable)
- Context length: 2,048 tokens
- Width: 512
- Transformer blocks: 8
- Attention heads: 8 (head dimension 64)
- Feed-forward width: 1,376
- Pre-RMSNorm, RoPE, causal scaled dot-product attention, SwiGLU
- Tied token embedding and language-model output weights
- PyTorch implementation; SDPA backend selected by PyTorch/device

## Scope
This stage implements the architecture and correctness tests only. It does not create a tokenizer, corpus, trained checkpoint, instruction tuning, vision/audio/video capability, or a claim of conversational quality. Those are separate stages requiring independently sourced data, compute, and evaluation.