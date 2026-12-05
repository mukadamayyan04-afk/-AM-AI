# AM NOVARA — Dataset Governance

## Independence
No AM HAIRA tokenizer, vocabulary, corpus, tokenized shard, checkpoint, training log or derivative may be imported. NOVARA vocabulary training starts from a fresh BPE model learned only from approved NOVARA corpus files.

## Intake gate
Record exact URL, revision, retrieval date, component/subset, language, license, source-level rights caveats, permitted model-training use, preprocessing, filtering, and SHA-256 hashes.

## Reviewed sources
- **AI4Bharat BPCC:** its dataset card lists CC0 packaging for BPCC-Mined, existing seed corpora and BPCC-BT; CC-BY-4.0 for BPCC-H-Wiki, BPCC-H-Daily and IN22 evaluation sets. The card explicitly says the publisher does not own the underlying source text. Do not interpret CC0 packaging as a blanket waiver of original source rights. Keep attribution/provenance. IN22 evaluation sets must remain evaluation-only.
- **Simple-Stories-Eng-Hin:** its repository README explicitly declares MIT. It is a synthetic/simple-story parallel dataset, not representative general pretraining. Its single file is about 9.38 GB. The README's sample loader points to another repository name, so verify the exact dataset revision and actual source before bulk ingestion.
- **Indic HPLT v2 community mirror:** blocked until exact license and source terms are verified.

## Processing
Unicode NFC; conservative control-character cleanup; length filters; paragraph/sentence-aware splitting; exact SHA-256 deduplication with a disk-backed SQLite index; stable hash-based train/validation split. Every processed record stores language, source ID, license label and content hash.

## Limitations
Language labels are passed through from source columns; this pipeline does not infer language. Exact deduplication does not catch near-duplicates. This is not a copyright or safety classifier. Vocabulary coverage and tokens-per-character must be evaluated per language before freezing.

## Intake run status (2026-12-04)
Source metadata was reviewed and the downloader/processor were implemented. No external records were successfully imported: the Hugging Face rows API returned a temporary resource-usage error, and the BPCC raw file endpoint returned HTTP 401 from the project sandbox. This is an access/service limitation, not a license approval. The pipeline must be rerun when a source is accessible.


## NOVARA dataset audit pipeline (2026-12-04)
Prepared dataset manifests now use schema v3 and record source and output SHA-256 hashes. The audit command checks malformed records, provenance completeness, exact cross-split duplicates, group leakage, language balance, and approximate near-duplicate candidates. Near-duplicate fingerprints are sampled and are review signals only. Current bounded pilot audit reports are stored at `docs/reports/indiccorp_dataset_quality_audit.json` and `docs/reports/simple_stories_dataset_quality_audit.json`. These checks do not replace legal/source-rights review or make either pilot sufficient for general pretraining.