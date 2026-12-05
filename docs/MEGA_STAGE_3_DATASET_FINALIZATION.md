# docs/MEGA_STAGE_3_DATASET_FINALIZATION.md

# AM NOVARA — Mega Stage 3: Dataset Finalization

**Started:** 2026-12-05  
**Scope:** Resolve existing dataset-audit evidence, strengthen source-level rights gates, restore missing reproducibility inputs, and prepare an approved-only corpus freeze.  
**Policy:** No third-party source is admitted to training on the basis of a repository or dataset-card label alone. Unresolved sources remain quarantined.

## Work package status

| WP | Work item | Current status | Evidence / blocker |
|---|---|---|---|
| 1 | IndicCorp near-duplicate reconciliation | Full-split scan complete; manual review partial | Fingerprinted all 281,482 records. Nine formatting/navigation-only duplicate variants were removed from a derivative; 314 SimHash candidates remain, including 16 train/validation and 1 validation/validation pair. Two cross-split pairs are high-similarity and all remaining candidates still need adjudication. |
| 2 | Publisher/source-rights review | Technical triage complete; approvals pending | Official cards/pages checked. No external publisher permission or legal clearance obtained. |
| 3 | Rights approval register | Gate implemented; approvals pending | Builder now requires exact source/revision, explicit underlying-rights and pretraining flags, HTTPS URLs with a hostname, real ISO calendar date, attribution, and review scope. Zero approvals remain; corpus admission stays blocked. |
| 4 | Restore/reacquire source artifacts | Complete for IndicCorp bounded sample | Reacquired the pinned 11-language sample; raw and prepared files are restored in the sandbox and remain git-ignored/quarantined. Other Stage 2 candidate source files are still absent. |
| 5 | Per-source attribution and obligations | Partial | Component distinctions and source caveats are documented; record-level evidence is still required. |
| 6 | English/Hinglish/code candidate clearance | Blocked | Gutenberg per-work review, HinGE upstream IITB terms, PHINC original-source/privacy review, and code repository snapshot/license verification remain. |
| 7 | Indic-language source expansion | Blocked/conditional | IndicCorp v2 scope/source rights unresolved; Sangraha and BPCC require component-level upstream review; HPLT underlying web text rights remain conditional. |
| 8 | Quality/privacy and benchmark contamination | Partial | Full IndicCorp near-duplicate scan and exact/group leakage checks completed. 314 candidates remain under review; a pinned evaluation manifest, full privacy audit and candidate-source audits are still outstanding. |
| 9 | Final corpus snapshot | Blocked | No approved sources; do not populate train/validation. |
| 10 | Coverage and balance report | Pending | Requires a rights-approved source inventory and reproducible data files. |

## WP 1 — IndicCorp full-split duplicate reconciliation

The exact bounded sample was reacquired from immutable revision `2d7285e6ce14fdb3fb2449c9f89427b9f582ac3f`. The initial Assamese dash/arrow variant was independently reproduced and resolved. The audit engine now supports `--near-duplicate-sample-limit 0`, which fingerprints every valid record across both splits rather than only the first 10,000 records.

The full scan covered **281,491** records in the prior reviewed derivative and surfaced 325 candidate pairs. Full-text review found 11 within-train pairs that became equivalent after conservative NFC/case-folding, navigation-prefix removal, punctuation-to-space normalization and whitespace collapse. Nine were formatting/navigation-only variants and were removed from a new derivative. Two were retained because whitespace changes may alter word boundaries and require native-language review.

The final reviewed derivative contains **275,891 train records** and has SHA-256 `b7b5facdb6239d86245bdbffb805ff3349ba686a5117361ddc4094318fbd30d3`. Validation remains **5,591 records**, SHA-256 `4c6a63d5661c895754d65356396af951afec4766ac0c57e623d814d5fc918ab5`. The full scan covered **281,482** records and surfaced **314** remaining candidate pairs: 297 train/train, 16 train/validation and 1 validation/validation. No exact train/validation duplicate hashes, group overlap or missing provenance were detected. Two train/validation candidates have text similarity ratios at or above 0.95; all 17 validation-involving candidates were inspected, but original URL/title/document identifiers are unavailable, so none were automatically removed. The remaining 297 train/train candidates are not all manually adjudicated.

The audit's `passed=true` represents exact/group/provenance integrity only; it does not clear the near-duplicate candidate list. The pretraining launcher now performs a full-split scan and refuses to proceed while any candidate remains. This is a conservative gate, not a claim that every SimHash candidate is a true duplicate.

Evidence: `docs/reports/indiccorp_full_near_duplicate_review.md`, redacted pair register `docs/reports/indiccorp_v2_sample_4m_x5_full_reviewed_audit_summary.json`, explicit keep/drop decisions `docs/reports/indiccorp_full_near_duplicate_decisions.json`, and reproduction tool `src/novara/data/reconcile_reviewed_duplicates.py`. The full local audit with source-text previews is not committed to the public repository.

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
- The corpus builder's approval predicate is now stricter: exact source/revision, `underlying_rights_reviewed=true`, `pretraining_permitted=true`, HTTPS evidence URLs with a hostname, non-empty attribution and review scope, plus a valid ISO calendar date are all required. Invalid dates such as `2026-99-99` and malformed HTTPS URLs fail closed.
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

## Verification run

- `tests/test_stage2_work5_6.py`: 10 focused approval/data-quality tests passed.
- `tests/test_stage3_dataset_finalization.py`: 3 evidence consistency tests passed.
- `tests/test_duplicate_reconciliation.py`: 2 normalization safety tests passed; word boundaries are preserved.
- `tests/test_source_rights_manifest.py`: fail-closed manifest assertion passed.
- Full-scan fixture test passed: `near_duplicate_sample_limit=0` fingerprints both train and validation records and reports the expected candidate.
- Python compilation passed for the updated audit, reconciliation, pretraining launcher and focused tests.
- The full repository suite could not be run in this current sandbox because its Python interpreter lacks `pytest` and `numpy`; `unittest discover` also reports import errors for suites requiring those dependencies. Do not interpret the focused pass as a full-suite pass.

## Next execution gates

1. Manually adjudicate the 314 full-split SimHash candidates. Prioritize the two high-similarity train/validation pairs and the two retained word-boundary variants; do not treat template similarity as a confirmed duplicate without source context.
2. Obtain publisher/source-owner clarification where rights scope is ambiguous; do not manufacture approvals.
3. Verify the candidate English/Hinglish/code sources at the individual work/repository/source level.
4. Re-run full quality, privacy, deduplication, provenance and benchmark-contamination checks with pinned evaluation manifests.
5. Only then create a non-empty, versioned train/validation snapshot from exact approved source revisions.