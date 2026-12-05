# AM NOVARA — IndicCorp Replacement Decision

Decision date: 2026-12-05  
Project decision: remove IndicCorp v2 from the active NOVARA data-acquisition and training plan.  
Replacement status: candidate selection started; **no replacement source is approved for training yet**.

## 1. What changed

- `ai4bharat-indiccorp-v2` is marked `excluded_by_project_decision_replacement_path` in `data/sources.json`.
- Existing IndicCorp sample files, hashes, audit reports, and review records are historical evidence. Keep them quarantined; do not delete, relabel as cleared, or include them in a new corpus.
- The model architecture, tokenizer, training engine, and existing tests are not changed by this dataset-source decision.

## 2. First replacement candidate: Sangraha Verified

Official dataset card: https://huggingface.co/datasets/ai4bharat/sangraha  
Immutable candidate revision currently recorded in the project registry: `8b813c3f62d37b2fa174d68c31e8b35ae2fe85e8`  
Declared dataset-card license: CC-BY-4.0.

The dataset card describes separate components:
- **Verified:** website text, OCR-extracted Indic PDFs, and transcribed audio/video.
- **Unverified:** filtered material from existing multilingual corpora.
- **Synthetic:** English Wikimedia translated into Indic languages and transliterated variants.

Decision:
- Verified is the only first component to evaluate for replacement.
- Unverified and Synthetic are excluded from the initial candidate path.
- The CC-BY-4.0 card declaration is not treated as proof that every underlying third-party item is cleared for model training or weight distribution.
- No Sangraha data has been imported or approved by this decision.

## 3. Required admission gates for Sangraha Verified

1. Re-fetch and pin the exact dataset card and immutable data-file revision; record file hashes.
2. Inspect a bounded sample while preserving source/document identifiers and any available source URLs.
3. Build a source-level provenance and rights matrix. Flag missing origins, third-party works, takedown signals, personal data, and unclear reuse terms.
4. Implement required CC-BY attribution and notices at the record/component level where applicable.
5. Run language identification/validation, quality checks, exact deduplication, cross-split leakage checks, and a full-corpus near-duplicate scan after intake.
6. Keep every unresolved rights/provenance record out of the approved training manifest.
7. Obtain qualified human/legal review for ambiguous source rights and a recorded authorized approval before setting any source approval to approved.
8. Only after all gates pass, create a new corpus manifest with a new source ID/revision and fresh hashes. Do not reuse IndicCorp manifests or token streams.

## 4. Other candidates — not approved

- Simple-Stories-Eng-Hin: hold pending exact pinned card, generation provenance, and translation lineage.
- BPCC: component-by-component review; packaging license does not automatically clear underlying texts. IN22 remains evaluation-only.
- Indic HPLT v2 community mirror: blocked pending reliable upstream license and source-rights evidence.
- HinGE/PHINC: hold pending upstream rights, component terms, privacy, and content review.
- Common Pile Project Gutenberg slice: per-work public-domain verification required; metadata alone is insufficient.

These are candidates for future review, not a substitute training corpus today.

## 5. Training and release consequences

- The existing IndicCorp sample remains quarantined.
- Do not start production pretraining from IndicCorp or Sangraha on the basis of this decision.
- The current rights approvals remain empty until actual authorized approvals are supplied.
- SFT requires a separate approved dataset and separate rights record.
- Evaluation and release must use actual trained checkpoints and reproducible reports; no placeholder checkpoint or synthetic smoke test may be represented as a trained model.

## 6. Official evidence

- Sangraha dataset card: https://huggingface.co/datasets/ai4bharat/sangraha
- Sangraha Verified component listing: https://huggingface.co/datasets/ai4bharat/sangraha/tree/main/verified
- Sangraha dataset paper: https://arxiv.org/abs/2403.06350
- Existing project rights review: [dataset_source_rights_review.md](dataset_source_rights_review.md)

## Current status

**IndicCorp replacement decision recorded. Sangraha Verified selected as the first candidate for review, not as a cleared source. Training remains blocked until source-level rights and human approval gates pass.**
