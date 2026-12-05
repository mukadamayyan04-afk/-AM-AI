# docs/reports/indiccorp_near_duplicate_reproduction.md

# IndicCorp v2 — Near-Duplicate Reproduction Report

**Review date:** 2026-12-05  
**Dataset:** `ai4bharat/IndicCorpV2`  
**Immutable revision:** `2d7285e6ce14fdb3fb2449c9f89427b9f582ac3f`  
**Scope:** Reproduce the single candidate surfaced by the original 10,000-record near-duplicate sample. This is not a full-corpus scan or a rights clearance.

## Reacquisition

The bounded intake was rerun from the immutable revision using five evenly spaced 4 MiB byte ranges per language across 11 languages. It reacquired 275,089 raw records and 226,331,762 UTF-8 text bytes. The prepared outputs reproduced the recorded hashes:

- Original train SHA-256: `0d724e1b4ebf58db048b2791836c20917d22efcc9f618f182883ee9f01388476`
- Original validation SHA-256: `4c6a63d5661c895754d65356396af951afec4766ac0c57e623d814d5fc918ab5`

The immutable revision and deterministic range settings matched the previous intake manifest.

## Full-record comparison

Both candidate hashes were found in the reacquired training split:

| Decision | Text SHA-256 | Prepared train line |
|---|---|---:|
| Keep | `a6b735adc9d7a1d86aadc4387d35c7d684cd02b4b37f90a1f7ba73f9cb0dbacc` | 2,041 |
| Drop | `8127d1006a13cf0e461e78621f1ca1e997d8e30f86da1660090059df6181becf` | 2,549 |

The full Assamese strings were compared. After Unicode NFC normalization, case-folding, and removal of the leading non-word decorative prefix, the complete text strings are identical. The retained record starts with a dash; the dropped variant starts with an arrow emoji. No sentence content differs.

**Decision:** keep the dash-prefixed record and drop the emoji-prefixed duplicate variant. The original `train.jsonl` remains unchanged; the reviewed derivative is `train.reviewed.jsonl`.

## Reproducibility result

- Reviewed training records: **275,900**.
- Reviewed training SHA-256: `58bab23c005073eca42a58f08994fa696e71db266f97e997134772d318f59423`.
- This exactly matches the hash in the previously committed reviewed audit artifact.
- Validation remains 5,591 records with the original hash unchanged.
- Re-run audit result: 0 surfaced near-duplicate candidates in the 10,000-record sample, 0 cross-split exact duplicates, 0 group leakage, no missing provenance, and `passed=true`.
- Reproduced audit JSON: `docs/reports/indiccorp_v2_sample_4m_x5_reviewed_quality_audit_reproduced.json`.

## Limitations and rights gate

The result resolves the one candidate found by the original sample-bounded scan. It does **not** prove that the entire 275,900-record training split contains no other near-duplicates. A larger or full-corpus comparison would be needed for that stronger claim.

This is only a content-deduplication decision. IndicCorp v2 remains quarantined from the final training corpus pending the separate publisher scope and underlying-source rights review documented in `docs/reports/dataset_source_rights_audit.md`. No training permission is inferred from this report.