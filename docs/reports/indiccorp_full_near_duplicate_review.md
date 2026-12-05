# docs/reports/indiccorp_full_near_duplicate_review.md

# IndicCorp v2 — Full near-duplicate review

**Dataset revision:** `2d7285e6ce14fdb3fb2449c9f89427b9f582ac3f`  
**Reviewed train SHA-256:** `b7b5facdb6239d86245bdbffb805ff3349ba686a5117361ddc4094318fbd30d3`  
**Validation SHA-256:** `4c6a63d5661c895754d65356396af951afec4766ac0c57e623d814d5fc918ab5`

## Full-split scan

- Fingerprinted **281,482** valid records across both splits: 275,891 train and 5,591 validation.
- Found **314** SimHash candidate pairs: 297 train/train, 16 train/validation, and 1 validation/validation.
- Hamming-distance distribution: {'1': 30, '3': 164, '2': 92, '0': 28}.
- Exact train/validation duplicate hashes: **0**.
- Cross-split group overlap: **0**.
- Missing provenance records: **0**.
- The base integrity audit passed. This does **not** clear the 314 near-duplicate candidates.

## Manual duplicate-variant decisions

A previous full-split scan surfaced 11 pairs that became equivalent after NFC/case-folding, navigation-prefix removal, punctuation normalization and whitespace collapse. Nine were confirmed as formatting/navigation-only variants and one record from each pair was removed from a new derivative. Two candidates were deliberately retained because whitespace changes may alter word boundaries and need native-language review.

- Additional records removed in this pass: **9**.
- New train count: **275,891**.
- New train SHA-256: `b7b5facdb6239d86245bdbffb805ff3349ba686a5117361ddc4094318fbd30d3`.
- Original raw and earlier reviewed files were not modified.
- Explicit keep/drop hashes and reasons: `docs/reports/indiccorp_full_near_duplicate_decisions.json`.
- Reproduction tool: `src/novara/data/reconcile_reviewed_duplicates.py`.

## Cross-split candidate review

There are **16** train/validation candidate pairs plus **1** validation/validation pair. All 17 were compared using complete record text; none were identical under conservative NFC/case-fold/whitespace normalization. **2** train/validation pairs have a SequenceMatcher ratio of at least 0.95 and remain high-priority review items.

Many of the inspected cross-split candidates appear to be repeated structured templates (for example, village amenities, road access, climate and utility summaries) with differing place-specific values or fields. The source sample lacks original URL/title/document identifiers, so template similarity cannot be conclusively separated from duplicated upstream source content. No cross-split record was automatically removed. The remaining 297 train/train candidates have not all been manually adjudicated.

## Training decision

**Not training-ready.** The pretraining launcher now requires a full-split scan and refuses to proceed while any SimHash candidate remains. This is intentionally conservative. The current audit's `passed=true` only means exact/group/provenance integrity checks passed; it does not mean near-duplicate review passed.

IndicCorp v2 also remains quarantined pending source-rights clarification. No license or training permission is inferred from this quality audit.

## Machine-readable evidence

- Redacted pair register (hashes and metrics only): `docs/reports/indiccorp_v2_sample_4m_x5_full_reviewed_audit_summary.json`.
- Full local audit output contains short text previews and is intentionally not committed to the public repository.