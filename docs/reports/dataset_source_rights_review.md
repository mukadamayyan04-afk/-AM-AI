# docs/reports/dataset_source_rights_review.md

# AM NOVARA — Dataset Source-Rights Review (Preliminary)

Review date: 2026-12-05

This is a provenance and license triage, not legal advice or a final clearance. A dataset-card license label does not automatically establish rights in every underlying text item.

| Source | Publisher declaration / evidence | Main risk | Intake decision |
|---|---|---|---|
| AI4Bharat IndicCorp v2 | Official dataset card says datasets created as part of the work are released under CC0. The existing sample is pinned to revision `2d7285e6ce14fdb3fb2449c9f89427b9f582ac3f`. | The card does not provide item-level source lineage for every sampled text. CC0 is a publisher declaration; confirm whether all underlying content falls within the publisher's rights/waiver. | **Conditional pilot only**; preserve attribution/provenance and seek source-level confirmation before final corpus freeze. |
| SmallScale Simple-Stories-Eng-Hin | Existing project intake metadata records MIT. Earlier bounded sample was imported from an immutable revision. | The exact historical dataset card/revision could not be independently re-opened during this review. Need inspect that exact revision, generation provenance and whether English/Hindi translations inherit any upstream obligations. | **Hold for final approval** until exact pinned card and source lineage are verified. |
| AI4Bharat Sangraha | Official card declares CC-BY-4.0. It describes Verified data as scraped websites, OCR from PDFs and transcribed audio/video; Unverified data is drawn from existing multilingual corpora; Synthetic is Wikimedia English translated into Indic languages and transliterated. | Attribution and source rights vary by component. The publisher's CC-BY label is not sufficient to clear third-party website, PDF, audio/video or upstream corpus rights. | Keep components separate. **Do not ingest Unverified or Synthetic yet**; Verified remains a candidate only after source-level sampling/rights review and attribution implementation. |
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

**Work 2 is partial, not complete.** IndicCorp, Sangraha and BPCC have useful publisher-level declarations, but source-level rights are not fully established. Simple-Stories-Eng-Hin still needs exact revision/card verification. No new source is approved for unconditional final-corpus inclusion by this report.