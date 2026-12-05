# AM NOVARA — Stages 11–12: Multilingual Corpus and Final Tokenizer

## Stage 11 — dataset acquisition and quality audit

Primary candidate: `ai4bharat/IndicCorpV2`, pinned to repository revision
`2d7285e6ce14fdb3fb2449c9f89427b9f582ac3f`. Its dataset card describes a
24-language Indic pretraining collection and declares CC0-1.0 for datasets
created as part of the work. The paper reports 20.9B tokens. The repository
lists approximately 275 GB of source files; NOVARA does not download the full
collection.

The intake tool takes deterministic, evenly spaced HTTP byte ranges from
11 Indic language files (Assamese, Bengali, Gujarati, Hindi, Kannada,
Malayalam, Marathi, Punjabi, Tamil, Telugu and Urdu). It checks immutable
revision URLs and HTTP Content-Range, hashes each downloaded range, trims
partial boundary lines, normalizes Unicode, checks dominant script, filters
short/invalid records, deduplicates exact text and redacts obvious email,
URL and phone-like patterns. It writes an acquisition audit and then uses the
existing stable hash split/manifest pipeline.

The publisher's CC0 declaration is recorded, not treated as a legal guarantee
for every underlying source item. The corpus is a candidate for research and
model training subject to source-level rights review. This bounded sample is
not a complete or representative copy of IndicCorpV2; it is not enough alone
to establish production-grade language coverage or quality.

### Stage 11 execution result

- 11 languages sampled: Assamese, Bengali, Gujarati, Hindi, Kannada, Malayalam, Marathi, Punjabi, Tamil, Telugu and Urdu.
- Three 2 MiB byte ranges per language file, pinned to the immutable revision; full source files were not downloaded.
- 81,900 unique cleaned source records were retained (about 67.9 MB UTF-8 text).
- Prepared split: 81,911 training records and 1,639 validation records. The prepared record count is higher than the intake count because 14 long documents were split into chunks.
- Preparation reported 7 duplicates and 346 too-short records filtered; the intake audit records per-language script checks and PII-pattern redactions.
- Full audit: `docs/reports/stage11_indiccorp_v2_audit.json`; prepared manifest: `docs/reports/stage11_indiccorp_v2_dataset_manifest.json`.

## Stage 12 — tokenizer

The final tokenizer is trained from the Stage 11 training split plus the
previously imported English/Hindi Simple-Stories pilot training split. This
gives the vocabulary examples from Latin and multiple Indic scripts. The
Simple-Stories source remains a narrow synthetic-story pilot and is not
represented as a broad English corpus.

The tokenizer trainer records SHA-256 hashes and byte sizes for all input
files, source-manifest hashes, special-token IDs, requested/actual vocabulary
sizes and tokenizer-file hash. Use `--require-exact-vocab` to fail closed if
the requested 32,000-token vocabulary cannot be reached. The resulting
32K tokenizer is a frozen vocabulary artifact, not proof of model capability.

### Stage 12 execution result

- Exact vocabulary: 32,000 tokens (strict exact-size gate passed).
- Special token IDs: PAD 0, UNK 1, BOS 2, EOS 3, SEP 4, USER 5, ASSISTANT 6.
- Tokenizer file: `tokenizers/novara_tokenizer_32k.json` (SHA-256: `d5d7ae3c6a84db70c13c4cec950bee18d6602e10f8802e097190f12e032526f5`).
- Manifest: `tokenizers/novara_tokenizer_32k.json.manifest.json`, including input and source-manifest hashes.
- Encode/decode round-trip passed for English, Roman Hinglish and all 11 sampled Indic scripts.
- English tokenizer exposure comes from the existing Simple-Stories pilot, not a broad English web corpus; Roman Hinglish passed round-trip but was not a dedicated training-data subset.

## Completion gates

- Stage 11: immutable source revision verified; sample audit and prepared
  train/validation manifests exist; per-language counts and filtering metrics
  reviewed.
- Stage 12: exact 32,000 vocabulary; all required special tokens present;
  multilingual encode/decode round-trip checks pass; artifact and corpus hashes
  recorded.
- Full foundation-model training remains separate and requires an adequate
  reviewed corpus, accelerator and evaluation.