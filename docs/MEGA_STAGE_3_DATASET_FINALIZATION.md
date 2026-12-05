# docs/MEGA_STAGE_3_DATASET_FINALIZATION.md

# AM NOVARA — Mega Stage 3: Dataset Finalization

**Started:** 2026-12-05  
**Scope:** Resolve existing dataset-audit evidence, strengthen source-level rights gates, restore missing reproducibility inputs, and prepare an approved-only corpus freeze.  
**Policy:** No third-party source is admitted to training on the basis of a repository or dataset-card label alone. Unresolved sources remain quarantined.

## Work package status

| WP | Work item | Current status | Evidence / blocker |
|---|---|---|---|
| 1 | IndicCorp near-duplicate reconciliation | Partially verified | Manual-review JSON records one duplicate-variant decision; reviewed audit reports one fewer train record and zero surfaced candidates. Raw JSONL files are absent from this workspace, so the underlying comparison cannot be independently replayed here. |
| 2 | Publisher/source-rights review | Technical triage complete; approvals pending | Official cards/pages checked. No external publisher permission or legal clearance obtained. |
| 3 | Rights approval register | Blocked by evidence | `data/rights_approvals.json` has zero approvals. This is the correct fail-closed state. |
| 4 | Restore/reacquire source artifacts | Pending | `data/raw/` and `data/processed/` are absent from the current sandbox. |
| 5 | Per-source attribution and obligations | Partial | Component distinctions and source caveats are documented; record-level evidence is still required. |
| 6 | English/Hinglish/code candidate clearance | Blocked | Gutenberg per-work review, HinGE upstream IITB terms, PHINC original-source/privacy review, and code repository snapshot/license verification remain. |
| 7 | Indic-language source expansion | Blocked/conditional | IndicCorp v2 scope/source rights unresolved; Sangraha and BPCC require component-level upstream review; HPLT underlying web text rights remain conditional. |
| 8 | Quality/privacy and benchmark contamination | Partial | Prior candidate audit exists, but raw inputs and an evaluation manifest are unavailable for a reproducible rerun. |
| 9 | Final corpus snapshot | Blocked | No approved sources; do not populate train/validation. |
| 10 | Coverage and balance report | Pending | Requires a rights-approved source inventory and reproducible data files. |

## WP 1 — IndicCorp duplicate evidence reconciliation

The committed evidence artifacts say:

- Original audit: 275,901 training records; one approximate candidate surfaced in a 10,000-record sample.
- Manual-review decision file: one candidate adjudicated as `duplicate_variant`; retain SHA-256 `a6b735adc9d7a1d86aadc4387d35c7d684cd02b4b37f90a1f7ba73f9cb0dbacc`; drop SHA-256 `8127d1006a13cf0e461e78621f1ca1e997d8e30f86da1660090059df6181becf`. The report says both Assamese records contain the same sentence and the dropped record differs by a decorative leading emoji.
- Reviewed audit: 275,900 training records, 5,591 validation records, zero surfaced near-duplicate candidates, zero cross-split exact duplicates and zero group leakage.

These artifacts are internally consistent on the one-record reduction. However, the exact raw/prepared JSONL files are absent from the current workspace. Therefore this stage records the adjudication as **documented and internally reconciled, but not independently reproducible in the current sandbox**. The 10,000-record sample is not a full-corpus near-duplicate guarantee. The candidate was train/train, not train/validation leakage.

## WP 2 — Source-rights review decisions

| Source | Evidence reviewed | NOVARA intake decision |
|---|---|---|
| IndicCorp v2 | Pinned card declares CC0 for datasets created as part of the work; AI4Bharat's general IndicCorp page describes scraped news/magazine/book sources and displays CC-BY-NC-4.0. The general page does not explicitly scope that license to v2. | Hold exact revision pending written publisher clarification and source-level provenance/rights. |
| Sangraha | CC-BY-4.0 card; Verified includes scraped websites, OCR and transcriptions; Unverified derives from existing corpora; Synthetic includes Wikimedia translations/transliterations. | Keep components separate; no component blanket-approved. |
| BPCC | Card distinguishes CC0 packaging for mined/seed/back-translation artifacts from CC-BY-4.0 human sets and says publisher does not own extracted text. IN-22 is an evaluation set. | Upstream rights by component required; IN-22 evaluation-only and excluded from training. |
| HinGE | CC-BY-4.0 declared; card says English/Hindi source sentences are from IITB. The official IITB corpus page declares CC-BY-NC-4.0 and says constituent corpora retain their respective licenses. | Hold pending upstream non-commercial and component-level source/derivative review. |
| PHINC | CC-BY-4.0 declared; dataset describes manually annotated Hinglish-English social-media pairs. | Hold pending original-source rights, privacy and content moderation review. |
| Project Gutenberg / Common Pile | Dataset card warns that license laundering and inaccurate per-record metadata may mislabel documents. | Verify each work against its original record and applicable jurisdiction; no bulk approval. |
| code-valid | Dataset card says repository-level license, no repository snapshot date, and possible generated/vendor files; only a permissive allowlist was sampled. | Verify each repository's immutable snapshot, license applicability and file provenance; current sample remains quarantined. |
| Simple-Stories-Eng-Hin | Existing project metadata records MIT, but the exact pinned card and generation/source lineage have not been independently archived and checked. | Hold from new training ingestion pending exact-revision card and lineage verification. |
| Indic HPLT v2 mirror | Packaging license declaration does not resolve rights in Common Crawl/Internet Archive underlying web text. | Conditional candidate only; preserve crawl provenance, privacy and takedown controls. |

### Rights gate result

- `data/rights_approvals.json` currently contains **zero** approvals.
- No third-party source is promoted to `approved_for_training`.
- This is not a legal opinion or publisher permission. Ambiguous sources remain excluded until sufficient evidence is obtained and reviewed.
- The current bounded IndicCorp sample and all Stage 2 candidate collections remain quarantined.

## Official references checked

- IndicCorp v2 pinned dataset card: https://huggingface.co/datasets/ai4bharat/IndicCorpV2/blob/2d7285e6ce14fdb3fb2449c9f89427b9f582ac3f/README.md
- AI4Bharat general IndicCorp page: https://indicnlp.ai4bharat.org/corpora/
- Sangraha dataset card: https://huggingface.co/datasets/ai4bharat/sangraha
- Sangraha component README: https://huggingface.co/datasets/ai4bharat/sangraha/blob/main/README.md
- BPCC dataset card: https://huggingface.co/datasets/ai4bharat/BPCC
- HinGE dataset card: https://huggingface.co/datasets/LingoIITGN/HinGE
- Official IITB corpus terms: https://www.cfilt.iitb.ac.in/iitb_parallel/
- PHINC dataset card: https://huggingface.co/datasets/LingoIITGN/PHINC
- Common Pile Project Gutenberg filtered card: https://huggingface.co/datasets/common-pile/project_gutenberg_filtered
- code-valid dataset card: https://huggingface.co/datasets/razhan/code-valid

## Next execution gates

1. Restore the exact IndicCorp raw/prepared files and verify their hashes before independently reproducing the duplicate decision and full audit.
2. Obtain publisher/source-owner clarification where rights scope is ambiguous; do not manufacture approvals.
3. Verify the candidate English/Hinglish/code sources at the individual work/repository/source level.
4. Re-run full quality, privacy, deduplication, provenance and benchmark-contamination checks with pinned evaluation manifests.
5. Only then create a non-empty, versioned train/validation snapshot from exact approved source revisions.