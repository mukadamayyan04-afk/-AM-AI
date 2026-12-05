# AM NOVARA — Stages 13–14

## Stage 13: GPU training readiness
- Added the planned 42M configuration: 32k vocabulary, 2,048 context, 8 layers, width 512 and 8 attention heads.
- Added a preflight report for parameter count, runtime/CUDA devices and a bounded optimizer-memory estimate.
- Added a require-CUDA option to prevent GPU-intended training from silently falling back to CPU.
- Added a synthetic benchmark to measure model execution on a selected environment. It is not corpus pretraining.

## Stage 14: evaluation and optimization readiness
- Existing held-out evaluator reports loss, perplexity, generation throughput, latency and CUDA peak memory.
- Added a synthetic forward/backward benchmark with warm-up, synchronization, AMP selection and explicit synthetic-data labels.
- Added tests for config, hardware reporting, benchmark smoke and refusal when explicitly requested CUDA is unavailable.

## Gates still open
- A final tokenizer with exactly 32,000 IDs must match the model configuration before text pretraining.
- The available corpus sample needs broader source and language review before full-scale pretraining.
- No 42M base-model training is claimed by these stages. Benchmarks use random synthetic tokens only.