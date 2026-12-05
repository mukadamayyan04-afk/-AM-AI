# AM NOVARA Tokenizer — Stage 2

## Implemented in this stage

1. Multilingual byte coverage: all UTF-8 scripts remain representable; corpus intake recognizes English, Hindi, Marathi, Roman Hinglish, Gujarati, Bengali, Tamil, Telugu, Kannada, Malayalam, Punjabi, Urdu, Assamese, Odia, Sanskrit, and additional explicitly named fields.
2. Code intake: Python, JavaScript/TypeScript, Java/Kotlin, C/C++, Rust, Go, Swift, C#, SQL, shell, HTML/CSS, JSON, YAML, TOML, Markdown and plain text files are read as source text.
3. Native encoder: BPE merges are applied by merge-rank priority queue.
4. Native decoder: merged token byte payloads are reconstructed and UTF-8 decoded.
5. Vocabulary training pipeline: target size, minimum frequency, corpus field selection and exact-size gate are supported. Final 32K training is not yet run because the audited corpus files referenced by old manifests are absent from this project workspace.
6. Save/load: native \`novara-byte-bpe-v2\` stores vocabulary, merge IDs, special token IDs, normalization and pre-tokenization metadata.
7. Model integration: tokenizer training CLI accepts \`--model-config\` and rejects vocabulary-size mismatch. Existing pretraining, SFT, evaluation and inference paths already check tokenizer/model vocabulary equality.
8. Testing/benchmarking: multilingual/code round-trip tests and a benchmark CLI are added. A direct Python smoke test passed. The targeted tokenizer suite ran in an isolated test environment: 10 tests passed. The full project suite remains unavailable here because PyTorch is not installed in the connected sandbox.

## Native training command

\`\`\`bash
python -m novara.tokenizer_train \\
  --input data/approved_multilingual data/approved_code \\
  --output tokenizers/novara_native_32k.json \\
  --vocab-size 32000 \\
  --min-frequency 2 \\
  --require-exact-vocab \\
  --model-config configs/novara-base-42m.json \\
  --source-manifest data/sources.json
\`\`\`

For JSONL/CSV sources, default fields include English, Hindi, Marathi, Roman Hinglish, other Indic-language fields, and common code/instruction fields. Use \`--fields\` to specify an explicit comma-separated field list.

## Benchmark command

\`\`\`bash
python -m novara.tokenizer_benchmark \\
  --tokenizer tokenizers/novara_native_32k.json \\
  --input data/approved_validation/sample.txt \\
  --repeats 3
\`\`\`

## Important corpus gate

The workspace currently contains only data intake documentation and source manifests. The prior 32K tokenizer manifest references processed corpus files that are not present here. That older tokenizer artifact is retained as a legacy compatibility input and is not copied or converted into the new native tokenizer. The final native 32K artifact must be trained from the approved raw/processed NOVARA corpora, with source hashes and language/script coverage recorded.

The new trainer is pure Python and uses an incremental pair index plus a lazy priority queue rather than rescanning every sequence for every merge. It is more suitable for a 32K vocabulary run than the simple Stage 1 prototype, but production-scale performance still needs measurement on the actual approved corpus and target hardware.

## Per-language quality report

After training, measure token fertility and round-trip quality by language:

```bash
python -m novara.tokenizer_quality \
  --tokenizer tokenizers/novara_native_32k.json \
  --input-jsonl data/processed/approved_validation.jsonl \
  --text-key text --language-key language \
  --output docs/reports/novara_tokenizer_quality.json
```

The report records tokens/character, characters/token, UTF-8 bytes/token, record counts and round-trip failures for each explicit language label. This is a tokenizer efficiency/coverage diagnostic, not a model capability evaluation.

## Final native tokenizer run

The exact-size training run completed successfully from three separate sources:

- IndicCorp v2 bounded 11-language sample: 81,911 train records.
- Simple-Stories English/Hindi bounded sample: 12,026 train records.
- NOVARA-authored tokenizer-only Roman Hinglish and code seed: 1,280 records.

Total tokenizer training records: **95,217**. The strict exact-size gate passed at **32,000 vocabulary entries**, and the model config gate matched `configs/novara-base-42m.json` at 32,000. The frozen artifact is `tokenizers/novara_native_32k.json`; its SHA-256 is `e764a1a10e39799b5691e23e1055a04005b859f29e6a0e2642c119e9de3304e1`. Its manifest includes all three training-file hashes and source/dataset manifest hashes.

A separate held-out quality set of 2,055 records covered 11 Indic language labels, English, Roman Hinglish, and Python, JavaScript, TypeScript, JSON, SQL and shell examples. All 20 reported language/domain groups passed encode/decode round-trip. Token fertility is recorded in `docs/reports/novara_native_tokenizer_quality.json`. The Hinglish/code seed is explicitly tokenizer-only and is not approved as language-model pretraining data.