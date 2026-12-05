# AM NOVARA

Independent language-model foundation with a freshly implemented PyTorch decoder-only Transformer.

## Completed foundations
- **Stage 1:** architecture foundation — RMSNorm, RoPE, causal attention, SwiGLU, tied embeddings and model tests.
- **Combined Stage 2–3 implementation:** independent byte-level BPE vocabulary trainer; UTF-8/Unicode corpus intake; cleaning, length filtering, paragraph-aware splitting, disk-backed exact deduplication, stable train/validation splits, source manifest and provenance metadata.

## Stage 2 — fresh BPE vocabulary
Install the project dependencies, then train from approved NOVARA corpus files only:

```bash
python -m pip install -e '.[dev]'
python -c "from novara.bpe import train_bpe; train_bpe(['data/processed/train.txt'], 'artifacts/novara-bpe.json', vocab_size=32000)"
```

This uses byte-level BPE with Unicode byte coverage. No existing tokenizer or vocabulary is loaded. Do not freeze the final vocabulary until a representative, balanced corpus is collected and token fertility is measured across every target language.

## Stage 3 — dataset intake
Review `data/sources.json` and `docs/DATA_GOVERNANCE.md` before collection. For a verified public Hugging Face dataset, fetch a bounded sample:

```bash
python -m novara.data.hf_rows \
  --dataset SmallScale/Simple-Stories-Eng-Hin --config default --split train \
  --limit 1000 --page-size 100 --source-id simple-stories-eng-hin \
  --license MIT --output data/raw/simple-stories-sample.jsonl
```

Prepare a TSV/CSV/JSONL corpus (the JSONL reader supports the Hugging Face rows wrapper):

```bash
python -m novara.data.prepare --input data/raw/pairs.jsonl \
  --text-columns english hindi --source-id simple-stories-eng-hin \
  --license MIT --output-dir data/processed
```

**Current data status:** a bounded 32 MiB sample was acquired from the immutable Simple-Stories-Eng-Hin revision, producing 6,121 bilingual story pairs. This is a narrow pilot corpus only; its dataset README does not provide independent generation provenance. The full 9.38 GB asset was not downloaded. See data/README.md and data/sources.json.

## Tests
```bash
pytest -q
```

## Scope boundary
This work creates a tokenizer trainer and data pipeline, not a trained language model. Stage 4–5 will handle pretraining and model checkpoints. No AM HAIRA weights, checkpoints, optimizer states, tokenizer, vocabulary, tokenized datasets, corpora or derived artifacts are reused.

## Stage 4–5: pretraining and model lifecycle
The independent training engine, token-stream encoder, validation/perplexity reporting, atomic checkpoints, resume support and sample-generation evaluator are implemented. See `docs/TRAINING.md` for commands.

**Stage 10 pilot training has run:** a fresh 15,881-token BPE tokenizer was trained from the bounded bilingual sample, then a 2.43M-parameter pilot model completed 100 CPU steps. This is not the proposed 42M base model; held-out perplexity remains very high and generated text is incoherent. Full base-model training still requires a much larger, provenance-reviewed corpus and verified accelerator hardware.

## Stage 6 — evaluation and optimization
Held-out perplexity/loss and reproducible inference profiling are implemented in novara.training.evaluate. See docs/EVALUATION_OPTIMIZATION.md. A pilot held-out evaluation exists, but real capability evaluation is blocked until a broader approved corpus, final tokenizer, and trained base checkpoint exist.

## Stage 7 — instruction fine-tuning and alignment
Instruction JSONL preparation and assistant-only masked supervised fine-tuning are implemented in novara.training.sft_data and novara.training.sft. Data governance is in docs/ALIGNMENT_DATA.md. This is supervised fine-tuning, not RLHF/DPO, and it has not been run on real instruction data or a trained base checkpoint.

## Stage 8 — multimodal expansion
Added pluggable vision/audio feature projectors, model inputs_embeds support, and a modality-manifest validator. These are integration foundations only: no raw-media encoders or trained multimodal weights are included. See docs/MULTIMODAL.md and docs/MULTIMODAL_DATA.md.

## Stage 9 — inference and deployment
Added native CPU/CUDA runtime, incremental token streaming, optional CPU dynamic INT8 quantization, a local FastAPI/SSE server and chat page, portable checkpoint/tokenizer export with hashes, and a local version registry. See docs/INFERENCE_DEPLOYMENT.md. Public production hosting and alternate export formats are not claimed.


## Stage 10 — dataset acquisition, tokenizer training and base pretraining
The end-to-end pipeline has been implemented and exercised on a bounded 32 MiB English/Hindi pilot: revision-pinned intake, provenance manifest, grouped bilingual train/validation split, BPE tokenizer training, token-stream encoding, 100-step CPU pilot pretraining, checkpoints and held-out evaluation. Full Stage 10 is **not complete**: the pilot dataset is too narrow, the final tokenizer is not frozen, and the connected runtime has no CUDA GPU. See `docs/STAGE10_DATA_AND_PRETRAINING.md` for exact metrics and remaining gates.

## Latest milestone: Stages 11–12

- IndicCorp v2 bounded intake and audit: `docs/STAGES_11_12.md`
- Final 32K tokenizer: `tokenizers/novara_tokenizer_32k.json`
- Tokenizer manifest and SHA-256: `tokenizers/novara_tokenizer_32k.json.manifest.json`

## Native Tokenizer v2 — Stage 1–2

The original Hugging Face Tokenizers-based 32K artifact remains as a legacy compatibility file. The new independent native implementation is pure Python and does not use that library for training:

- Native byte-level BPE trainer and codec: `src/novara/bpe.py`
- Frozen exact 32K artifact: `tokenizers/novara_native_32k.json`
- Hash/provenance manifest: `tokenizers/novara_native_32k.json.manifest.json`
- Per-language validation report: `docs/reports/novara_native_tokenizer_quality.json`
- Stage documentation: `docs/TOKENIZER_STAGE_1.md` and `docs/TOKENIZER_STAGE_2.md`

The native vocabulary was trained on 95,217 records across a bounded 11-Indic-language sample, English/Hindi stories, and a clearly labeled project-authored Roman Hinglish/code tokenizer seed. The exact 32,000-token gate and 42M model-config vocabulary check passed. All 20 held-out language/domain groups passed byte-perfect normalized encode/decode round-trip. Token fertility metrics are reported separately; they do not prove language-model quality. The small synthetic Hinglish/code seed is tokenizer-only, not general pretraining data.

The package initializer now lazily imports PyTorch model classes so tokenizer/data utilities can be used and tested independently of the model runtime.

## Combined pretraining validation and launcher (Mega Stage 1 WP 3+4)

Use the fail-closed launcher after selecting a dataset manifest and its exact
train/validation files:

```bash
python -m novara.training.pretrain \
  --config configs/novara-base-42m.json \
  --train-jsonl data/processed/indiccorp_v2_sample/train.jsonl \
  --validation-jsonl data/processed/indiccorp_v2_sample/validation.jsonl \
  --dataset-manifest data/processed/indiccorp_v2_sample/dataset_manifest.json \
  --tokenizer tokenizers/novara_native_32k.json \
  --validate-only
```

The imported corpus is a bounded research sample, so a pilot run additionally
requires the explicit `--allow-pilot-corpus` acknowledgement. The 42M run
requires CUDA and will not silently fall back to CPU. `--allow-cpu-smoke` is
restricted to reduced configurations below 10M parameters. See
`docs/STAGE_1_WORK_PACKAGE_3_4.md` for completion gates and limitations.

## Ultra Stage — hybrid capability expansion

The Ultra Stage adds a truthful capability registry and deterministic task router for multilingual chat, coding, app/website development, math/reasoning, attributed research, image understanding/generation, video understanding/generation, and audio understanding. Media-generation and media-understanding routes explicitly require separately configured specialist backends; the 42M text core is not represented as a standalone image/video generator. See `docs/ULTRA_STAGE_HYBRID_CAPABILITIES.md` and `configs/novara-ultra-capabilities.json`.

Colab smoke check (no dataset download and no training):

```bash
python scripts/colab_ultra_preflight.py
```

This validates routing scaffolding and optionally counts non-empty nested `raw_row.text` values in the Sangraha sample files. It does not approve data rights, complete duplicate review, or authorize pretraining.
