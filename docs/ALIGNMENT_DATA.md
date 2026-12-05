# NOVARA instruction-data governance

Before adding instruction data, record source URL/name, version/date, license and redistribution terms, collection method, allowed use, language/domain, record count, and SHA-256 manifest. Keep training and validation records disjoint. Exclude private or identifying personal data unless there is a documented lawful basis and approved handling. Remove duplicated, malformed, low-quality, and contradictory pairs. Review representative samples in every target language.

Safety examples should teach refusal or safe redirection for requests that would facilitate harm, while preserving helpful answers to benign educational questions. Avoid collecting detailed harmful instructions as target completions. Maintain a separate adversarial evaluation set; never train on the benchmark. Supervised fine-tuning is not a safety guarantee.

The SFT formatter supports `--require-provenance` to require source and license fields on every input row. When using this mode, the input schema should include at minimum `source` and `license` alongside `instruction`/`output` or `messages`. Source metadata must be independently reviewed; the presence of a string field does not establish that a dataset is legally reusable.


## Production SFT admission (Mega Stage 4)

For production SFT, every input record must include `source_id`, immutable `source_revision`, and `license`; prepare with `--require-provenance`. The formatter preserves those fields in encoded train/validation rows and writes schema-v4 output hashes and tokenizer identity. Training then requires `data/sft_rights_approvals.json` to contain an exact matching approval with `status=approved_for_training`, `underlying_rights_reviewed=true`, `sft_permitted=true`, `privacy_reviewed=true`, an `approved_licenses` list that includes the record license, HTTPS evidence URLs, attribution text, review scope, and a valid ISO review date. The register is currently empty, so production SFT admission is blocked. Never add an approval merely to make a training command pass; it must be based on actual source-owner/rightsholder evidence and review.