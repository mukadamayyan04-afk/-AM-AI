# AM NOVARA — Mega Stage 2: Training & Intelligence

This stage contains six work packages. A package is only complete when its evidence gate is met; code scaffolding is not a substitute for a trained model.

## WP 1 — Runtime verification

- The connected ProductOS sandbox runs Python 3.11.2.
- A temporary isolated environment installed pytest 9.2.0 and NumPy 2.4.6.
- An isolated Python 3.11 environment installed pytest 9.2.0, NumPy 2.4.6 and CPU PyTorch 2.15.0.
- Full suite result: **65 passed**, 3 non-blocking quantization deprecation/user warnings.
- The connected ProductOS runtime itself remains CPU-only; `torch.cuda.is_available()` is false.
- `.github/workflows/novara-tests.yml` installs CPU PyTorch and runs the complete suite on pushes, pull requests and manual dispatch. The workflow was committed and pushed, but its remote run status could not be retrieved through the connected GitHub Actions integration (404); no remote CI pass is claimed.

## WP 2 — Larger, reviewed pretraining data

### Selected candidate

`ai4bharat/sangraha`, pinned to revision `8b813c3f62d37b2fa174d68c31e8b35ae2fe85e8`, declares CC-BY-4.0 in its official dataset card. Its `verified`, `unverified` and `synthetic` components have different provenance profiles and must remain separate.

The initial Sangraha `verified` rows API attempt was blocked: the service tried to scan about 966 MB, exceeding its 300 MB scan limit, and its preview endpoint returned 500. No Sangraha records were retained. A future intake needs a range-capable reader over immutable revision-addressed Parquet files. The `unverified` component stays excluded pending upstream terms and quality review; the `synthetic` component stays separate because it includes translations and transliterations.

### Reacquired IndicCorp v2 sample

A larger sample was successfully reacquired from immutable revision `2d7285e6ce14fdb3fb2449c9f89427b9f582ac3f` using five evenly spaced 4 MiB ranges per language across 11 Indic languages:

- 275,089 raw records and 226,331,762 UTF-8 text bytes.
- Prepared output: 275,901 train records and 5,591 validation records (44 long documents split into chunks).
- 36 exact duplicates removed; 1,590 short records filtered; 1 low-quality row filtered.
- Audit: 0 cross-split exact duplicates, 0 group leakage, 0 missing provenance; one approximate near-duplicate candidate in the 10,000-record fingerprint sample, within train only and requiring manual review.
- Native 32K tokenizer encoding produced **69,302,038 train tokens** and **1,389,777 validation tokens**; max token ID 31,999. Memory-mapped token-stream batch checks passed.
- This is about **1.66 training tokens per 42M model parameter**. A commonly cited 20-token/parameter compute-optimal heuristic would be about 834M train tokens; it is a planning heuristic, not a hard law. Current sample is far below that scale.
- The sample has no English records, so English, Roman Hinglish and code coverage still need reviewed sources.
- The publisher declares CC0-1.0; this is still a bounded sample, and source-level rights review remains required.

The raw and prepared JSONL files are in ignored `data/raw/` and `data/processed/` paths, not committed to Git. Re-run `python -m novara.data.indiccorp_intake --bytes-per-range 4194304 --ranges-per-language 5 --output data/raw/indiccorp_v2_sample_4m_x5.jsonl --manifest docs/reports/indiccorp_v2_sample_4m_x5_intake.json --output-dir data/processed/indiccorp_v2_sample_4m_x5` if the sandbox data is absent. Audit reports are committed under `docs/reports/`.

## WP 3 — Verified GPU environment

The ProductOS sandbox currently has no `nvidia-smi` executable and no PyTorch package. A real GPU run requires a separate verified CUDA environment. The existing preflight and `--require-cuda` gate must remain fail-closed; never report CPU as a substitute for the 42M run.

## WP 4 — 42M foundation pretraining

The existing launcher validates dataset hashes, schema, leakage, tokenizer identity and hardware before training. It must only run after WP 2 and WP 3 gates pass. No 42M pretraining run or useful base checkpoint is claimed yet.

## WP 5 — Approved instruction dataset

Prepare separate train and validation instruction data with per-record source/license provenance. Review factual quality, language coverage, privacy, safety, duplicates and benchmark contamination. The existing SFT formatter supports assistant-only loss masking; it does not create or license training examples.

## WP 6 — Actual SFT run

Run only from a real NOVARA base checkpoint and an approved instruction dataset. Record the base checkpoint hash, tokenizer identity, dataset manifest hashes, hardware, hyperparameters, validation loss/perplexity and best/latest checkpoint hashes. No SFT run is claimed yet.

## Current gate summary

| Work package | Status | Evidence / blocker |
|---|---|---|
| 1. Runtime verification | <strong>Passed locally</strong> | 65/65 full tests pass in isolated CPU PyTorch environment; GitHub Actions run still pending |
| 2. Larger reviewed data | Partial | 275,089 raw records / 69.3M train tokens reacquired and audited; English coverage, near-duplicate review and broader source review remain |
| 3. GPU environment | Blocked | No CUDA GPU exposed in ProductOS sandbox |
| 4. 42M pretraining | Blocked | Requires WP 2 and WP 3 |
| 5. Approved SFT data | Pending | No approved instruction corpus supplied or imported |
| 6. SFT training | Blocked | Requires a real base checkpoint and WP 5 |

No model-quality, reasoning, or safety capability claim should be made from tokenizer tests or pipeline checks.

## WP 2A + WP 2B — Near-duplicate and source-rights review (2026-12-05)

### WP 2A — IndicCorp near-duplicate candidate

- Rechecked the latest committed report `docs/reports/indiccorp_v2_sample_4m_x5_quality_audit.json`.
- It reports one SimHash candidate among 10,000 sampled records. Both records are in the **training split**, have Hamming distance 0, and show the same Assamese sentence prefix. The visible samples differ in leading punctuation/emoji and truncation position.
- This is strong evidence of a likely formatting/near-duplicate pair, but **not a verified full-record match**: the raw and prepared JSONL files are ignored by Git and were not present in the connected project sandbox during this review. The full records could therefore not be compared.
- Decision: keep the pair flagged; do not claim manual verification is complete. Before final corpus freeze, retrieve the exact source records by their SHA-256 values (`a6b735adc9d7a1d86aadc4387d35c7d684cd02b4b37f90a1f7ba73f9cb0dbacc` and `8127d1006a13cf0e461e78621f1ca1e997d8e30f86da1660090059df6181becf`), compare full normalized text, and remove one only if it is confirmed duplicate. This is train/train duplication, not train/validation leakage.

### WP 2B — Public source and licensing cross-check

The project’s source-rights report was checked against current official dataset cards/pages:

- **IndicCorp v2:** the exact pinned card declares CC0 for datasets created as part of the work. AI4Bharat’s general IndicCorp page says the corpus was scraped from thousands of web sources, mainly news, magazines and books, and displays a CC-BY-NC-4.0 license for IndicCorp. The general page does not explicitly identify v2, so this is a version/scope ambiguity, not proof that the v2 card is overridden. Keep the sample quarantined pending written publisher clarification for this exact revision and source-level rights.
- **Sangraha:** official card declares CC-BY-4.0 and separates Verified, Unverified and Synthetic. The README describes web/PDF/audio-video-derived Verified material, existing-corpus-derived Unverified material, and Wikimedia-derived translated/transliterated Synthetic material. Keep components separate; repository-level CC-BY does not itself document every underlying work’s rights.
- **BPCC:** official card distinguishes CC0 packaging from underlying text and explicitly says the publisher does not own the extracted text. Component-level upstream rights review remains required; IN-22 stays evaluation-only.
- **HinGE:** official card declares CC-BY-4.0 and says the parallel English/Hindi source sentences come from the IITB English-Hindi corpus. The human-generated Hinglish field was selected, but upstream source obligations still need confirmation.
- **PHINC:** official card declares CC-BY-4.0 and describes social-media code-mixed text. The declaration does not independently settle rights/privacy for every original social post.
- **Common Pile Project Gutenberg:** its own card warns that inaccurate metadata and license laundering can mislabel individual documents. Verify each work against its original record and relevant jurisdiction; do not rely only on the row label.

### Review outcome and gate

- Technical source-rights triage is complete and documented; it is **not legal advice, legal clearance, or publisher permission**.
- No reviewed third-party source is promoted to blanket-approved training status by this check.
- IndicCorp v2, Sangraha, BPCC, HinGE, PHINC, code-valid and Project Gutenberg candidates remain subject to the specific source-level gates recorded in `docs/reports/dataset_source_rights_audit.md` and `data/sources.json`.
- No external publisher confirmation was obtained in this review. Training intake remains fail-closed until rights and attribution evidence is documented.
- Near-duplicate manual verification remains **blocked on access to the exact raw records**; do not freeze the corpus or silently discard a record based only on sampled text prefixes.

### Official references checked

- IndicCorp v2 pinned card: https://huggingface.co/datasets/ai4bharat/IndicCorpV2/blob/2d7285e6ce14fdb3fb2449c9f89427b9f582ac3f/README.md
- AI4Bharat IndicCorp overview: https://indicnlp.ai4bharat.org/corpora/
- Sangraha card: https://huggingface.co/datasets/ai4bharat/sangraha
- BPCC card: https://huggingface.co/datasets/ai4bharat/BPCC
- HinGE card: https://huggingface.co/datasets/LingoIITGN/HinGE
- PHINC card: https://huggingface.co/datasets/LingoIITGN/PHINC
- Common Pile Project Gutenberg card: https://huggingface.co/datasets/common-pile/project_gutenberg
