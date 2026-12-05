# data/README.md

# NOVARA data intake

## Current pilot source
See `sources.json` and `../docs/DATA_GOVERNANCE.md`.

- Source: [SmallScale/Simple-Stories-Eng-Hin](https://huggingface.co/datasets/SmallScale/Simple-Stories-Eng-Hin)
- Immutable revision: `ddaf1f20ae85a6d72adcc1b32e14f98ab4c13a0a`
- License declared by the dataset card: MIT
- 32 MiB bounded HTTP Range intake: 6,121 complete bilingual rows
- Processed records: 11,676 train and 566 validation language records
- The source README says the Hindi stories are translations and describes the corpus as synthetic/simple stories, but does not document independent generation provenance. This is a pilot dataset, not sufficient evidence for a general-purpose model corpus.

## Acquisition
The HF dataset viewer's paginated rows endpoint returned HTTP 501 for this dataset. The project therefore fetched a bounded 32 MiB byte range from the immutable dataset revision and retained only complete JSONL records. The full 9.38 GB asset was not downloaded.

The reusable viewer intake module supports revision-pinned metadata, paginated rows where available, and a clearly labeled first-rows fallback.

## Preparation
The processor supports UTF-8 TXT, CSV, TSV and JSONL. It:
- normalizes Unicode to NFC and cleans control characters;
- filters short records and splits long records;
- deduplicates by SHA-256 using a disk-backed SQLite index;
- groups bilingual columns before splitting, so an English/Hindi pair cannot leak across train and validation;
- retains source/license/hash/group metadata and dataset revision in the manifest.

## Tokenizer and pretraining pilot
The tokenizer trainer accepts TXT, JSONL, CSV and TSV. The current pilot tokenizer was trained from the processed English/Hindi train split:
- requested vocabulary: 32,000
- actual vocabulary: 15,881 (the pilot sample did not contain enough distinct merges to fill the requested vocabulary)
- tokenizer is pilot-only and must not be treated as the final 32k production tokenizer.

A 2.43M-parameter pilot model was trained for 100 CPU steps on the bounded sample. This validates the pipeline and checkpoint lifecycle only. Its held-out perplexity remains very high and generated text is not coherent. It is not the 42M proposed base model and does not establish language competence.

## Next prerequisites
Before general base-model training:
1. Obtain a much larger, diverse corpus with traceable source provenance and rights review.
2. Add more natural Hindi, Romanized Hinglish, English, code, and additional desired languages in deliberate proportions.
3. Train and freeze a final tokenizer on the complete approved corpus.
4. Use verified accelerator hardware with enough memory for the intended base config.
5. Run meaningful pretraining and held-out evaluations; retain checkpoints and metrics.

Do not use the small pilot corpus or its checkpoint as evidence that NOVARA is a finished general-purpose LLM.

## Native tokenizer corpus reconstruction

For the independent native tokenizer v2, the bounded IndicCorp v2 sample was re-acquired at the same immutable revision and the bounded Simple-Stories sample was reconstructed at its pinned revision. Their train/validation manifests are retained under `data/processed/`. A small project-authored Roman Hinglish/code seed is stored at `data/tokenizer_corpus/hinglish_code_seed.jsonl` and is approved for tokenizer training only, not general language-model pretraining. The final tokenizer manifest records hashes for every training input and source manifest.


## Dataset quality audit
Prepared manifests include source/output SHA-256 hashes and split metadata. Run `python -m novara.data.audit --train <train.jsonl> --validation <validation.jsonl> --output <report.json>` to verify provenance, exact duplicate leakage, group leakage, and approximate near-duplicate candidates. The near-duplicate check is sampled and advisory only. See `docs/reports/` for the current bounded pilot reports.


## Mega Stage 2 Work 3 + 4 — English, Hinglish and code candidates

The bounded collection is stored in `data/raw/stage2_work3_4/` (git-ignored). It contains 79 English Public-Domain-labelled Common Pile/Project Gutenberg candidates, 4,795 human-generated HinGE Roman Hinglish variants, 13,669 PHINC Roman Hinglish sentences, and 500 Python code samples selected from repository-level permissive-license labels. The reproducible collector is `src/novara/data/collect_stage2_work3_4.py`. See `docs/reports/stage2_work3_4_collection_report.md` for SHA-256 values, source revisions, quality checks and rights restrictions. **None of these new third-party samples is cleared for final training yet.**

## Mega Stage 2 Work 5 + 6 — Corpus freeze gate and audit

The fail-closed source approval register is `rights_approvals.json`. It requires an exact source ID and immutable revision, explicit training approval, underlying-rights review and pretraining permission flags, HTTPS evidence URLs, attribution text, review scope, and an ISO-format review date. It currently contains zero approvals. Therefore corpus snapshot v0.1.0 under `data/processed/final_corpus_v0.1.0/` intentionally has empty train and validation splits. Do not treat the empty snapshot as a trained-data release.

The builder is `src/novara/data/build_stage2_final_corpus.py`. It audits the available Work 3+4 candidate files, creates a separate exact-deduplicated quarantine derivative, and never changes raw candidate files. Work 6 report: `docs/reports/stage2_work5_6_report.md`. The 19,043 candidate rows include 17 excess normalized exact duplicates; all remain quarantined. Benchmark contamination and the unavailable IndicCorp prepared-data audit remain outstanding.