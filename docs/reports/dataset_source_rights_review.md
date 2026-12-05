# docs/reports/dataset_source_rights_review.md

# AM NOVARA — Dataset Source-Rights Review (Preliminary)

Review date: 2026-12-05

This is a provenance and license triage, not legal advice or a final clearance. A dataset-card license label does not automatically establish rights in every underlying text item.

| Source | Publisher declaration / evidence | Main risk | Intake decision |
|---|---|---|---|
| AI4Bharat IndicCorp v2 | Official dataset card declares CC0 for datasets created as part of the work; existing sample is pinned to revision `2d7285e6ce14fdb3fb2449c9f89427b9f582ac3f`. | Item-level source lineage and scope of publisher rights remain unclear. | **Excluded from active replacement path by project decision**; historical sample and reports remain quarantined. No legal conclusion is made. |
| SmallScale Simple-Stories-Eng-Hin | Existing project intake metadata records MIT. Earlier bounded sample was imported from an immutable revision. | The exact historical dataset card/revision could not be independently re-opened during this review. Need inspect that exact revision, generation provenance and whether English/Hindi translations inherit any upstream obligations. | **Hold for final approval** until exact pinned card and source lineage are verified. |
| AI4Bharat Sangraha | Official card declares CC-BY-4.0. Verified contains website text, OCR from PDFs and transcribed audio/video; Unverified derives from existing multilingual corpora; Synthetic uses translated/transliterated Wikimedia. | Attribution and underlying source rights vary by component; card-level license does not establish all third-party rights. | **First replacement candidate only**: Verified may proceed to bounded provenance/quality review. No component is approved for training yet; Unverified and Synthetic remain excluded. |
| AI4Bharat BPCC | Official card lists different licenses by component: several mined/seed/back-translation packages CC0, BPCC-H-Wiki/H-Daily and IN-22 CC-BY-4.0. It explicitly says the publisher does not own the extracted text and licenses the packaging. | Packaging license is not a grant of rights to the underlying text. IN-22 is an evaluation set and must not enter training. | Component-by-component review only. **Exclude IN-22 from training**; hold other components until upstream/source rights are checked. |
| Indic HPLT v2 community mirror | Existing source manifest marks license unverified. | No verified license evidence in the project record. | **Blocked; do not ingest.** |

## Source evidence

- IndicCorp v2 official dataset card: https://huggingface.co/datasets/ai4bharat/IndicCorpV2
- Simple-Stories-Eng-Hin candidate: https://huggingface.co/datasets/SmallScale/Simple-Stories-Eng-Hin
- Sangraha official dataset card and component description: https://huggingface.co/datasets/ai4bharat/sangraha
- BPCC official dataset card and component license table: https://huggingface.co/datasets/ai4bharat/BPCC

## Required evidence before source approval

1. Pin an immutable revision for every source and retain the exact card/README snapshot.
2. Identify the origin and license of underlying content, not just the dataset wrapper.
3. Record attribution obligations, notices and redistribution restrictions per component.
4. Exclude evaluation/benchmark material from training.
5. Keep synthetic, translated, scraped, OCR, transcribed and naturally authored text in separate provenance buckets.
6. Obtain qualified legal review for ambiguous or high-risk sources before commercial or public model release.

## Current decision

**IndicCorp v2 is excluded from the active NOVARA replacement path by project decision. Sangraha Verified is the first replacement candidate for bounded review, not an approved training source.** Work 2 remains partial: source-level rights, attribution, provenance, and human approval are not complete. Simple-Stories-Eng-Hin still needs exact revision/card verification. No source is approved for unconditional final-corpus inclusion by this report.

See [indiccorp_replacement_decision.md](indiccorp_replacement_decision.md) and the current [source registry](../../data/sources.json) for the active replacement path.