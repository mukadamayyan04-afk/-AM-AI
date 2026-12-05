# AM NOVARA — Stage 10: Dataset Acquisition, Tokenizer Training & Base Pretraining

## Stage 10 outcome

The complete engineering path is implemented and exercised end-to-end on a bounded pilot sample. The full general-purpose base-model training gate remains open because the available source sample is narrow and the connected ProductOS runtime is CPU-only.

### 1. Dataset acquisition
- Source: [SmallScale/Simple-Stories-Eng-Hin](https://huggingface.co/datasets/SmallScale/Simple-Stories-Eng-Hin)
- Immutable revision: `ddaf1f20ae85a6d72adcc1b32e14f98ab4c13a0a`
- Dataset card declares MIT, English/Hindi story pairs, and approximately 1.72M rows in a 9.38 GB asset.
- Acquired a bounded 32 MiB range, yielding 6,121 complete JSONL records.
- Prepared 11,676 language records for training and 566 for validation.
- Grouped bilingual pairs before splitting to prevent English/Hindi pair leakage across train/validation.
- Limitation: README describes the corpus as synthetic/simple stories and Hindi as translated from English, but does not provide independent generation provenance. It is not sufficient by itself for a broad general-purpose corpus.

### 2. Tokenizer
- Implemented revision-pinned bounded Hugging Face intake and TXT/JSONL/CSV/TSV BPE ingestion.
- Trained a fresh NOVARA byte-level BPE tokenizer from the pilot training split.
- Requested vocabulary: 32,000; actual vocabulary: 15,881, because the bounded sample did not support the requested number of distinct merges.
- Special token IDs recorded in the tokenizer manifest.
- This is a pilot tokenizer, not the final 32k tokenizer for the proposed base configuration.

### 3. Base-model pretraining pilot
- Encoded 7,393,187 train tokens and 362,574 validation tokens.
- Trained a 2,428,672-parameter pilot configuration for 100 steps on CPU.
- Best recorded validation loss: 7.2678.
- Separate held-out evaluation: loss 6.9705; perplexity approximately 1,064.7.
- Generated sample remains incoherent. These results show the code path executes; they do not demonstrate useful language competence.
- This is not the proposed 42M-parameter base configuration.

## Hardware constraint
The connected ProductOS environment reports PyTorch 2.15.0+cpu and CUDA unavailable. A previous T4 environment is separate and is not connected to this project execution. No GPU run is claimed.

## Full Stage 10 completion gates still open
- A much larger and more diverse, source-traceable corpus is required.
- The final tokenizer must be retrained and frozen on that approved corpus.
- The proposed 42M base configuration must be trained on verified suitable accelerator hardware.
- Meaningful held-out evaluations and a quality review must pass before calling NOVARA a capable base LLM.

The Stage 10 data/tokenizer/training pipeline is implemented, tested and demonstrated with a pilot. Full foundation-model training is not complete.