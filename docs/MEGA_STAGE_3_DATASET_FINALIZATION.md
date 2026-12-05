# docs/MEGA_STAGE_3_DATASET_FINALIZATION.md

# AM NOVARA — Mega Stage 3: Dataset Finalization

**Started:** 2026-12-05  
**Scope:** Resolve existing dataset-audit evidence, strengthen source-level rights gates, restore missing reproducibility inputs, and prepare an approved-only corpus freeze.  
**Policy:** No third-party source is admitted to training on the basis of a repository or dataset-card label alone. Unresolved sources remain quarantined.

## Work package status

| WP | Work item | Current status | Evidence / blocker |
|---|---|---|---|
| 1 | IndicCorp near-duplicate reconciliation | Verified for the surfaced candidate; sample-bounded | Reacquired the exact pinned sample, found both full records by SHA-256, confirmed identical Assamese text after removing only the leading decorative prefix, recreated the reviewed train file with the recorded SHA-256, and reran the audit. This does not prove the full corpus has no other near-duplicates. |
| 2 | Publisher/source-rights review | Technical triage complete; approvals pending | Official cards/pages checked. No external publisher permission or legal clearance obtained. |
| 3 | Rights approval register | Gate implemented; approvals pending | Builder now requires exact source/revision, explicit underlying-rights and pretraining flags, HTTPS URLs with a hostname, real ISO calendar date, attribution, and review scope. Zero approvals remain; corpus admission stays blocked. |
| 4 | Restore/reacquire source artifacts | Complete for IndicCorp bounded sample | Reacquired the pinned 11-language sample; raw and prepared files are restored in the sandbox and remain git-ignored/quarantined. Other Stage 2 candidate source files are still absent. |
| 5 | Per-source attribution and obligations | Partial | Component distinctions and source caveats are documented; record-level evidence is still required. |
| 6 | English/Hinglish/code candidate clearance | Blocked | Gutenberg per-work review, HinGE upstream IITB terms, PHINC original-source/privacy review, and code repository snapshot/license verification remain. |
| 7 | Indic-language source expansion | Blocked/conditional | IndicCorp v2 scope/source rights unresolved; Sangraha and BPCC require component-level upstream review; HPLT underlying web text rights remain conditional. |
| 8 | Quality/privacy and benchmark contamination | Partial | IndicCorp reviewed-split quality and leakage audit rerun successfully. A pinned evaluation manifest is still unavailable; full privacy and candidate-source audits remain outstanding. |
| 9 | Final corpus snapshot | Blocked | No approved sources; do not populate train/validation. |
| 10 | Coverage and balance report | Pending | Requires a rights-approved source inventory and reproducible data files. |

## WP 1 — IndicCorp duplicate evidence reconciliation

The original audit surfaced one candidate in a 10,000-record sample. The bounded sample was reacquired from immutable revision `2d7285e6ce14fdb3fb2449c9f89427b9f582ac3f`; the original prepared train and validation SHA-256 values reproduced exactly. Both candidate records were found in the train split by their recorded text hashes. Full Assamese text comparison confirmed that, after Unicode NFC normalization, case-folding and removal of the leading decorative non-word prefix, the complete strings are identical. The kept record begins with a dash; the dropped variant begins with an arrow emoji.

The original train file was left unchanged. A separate `train.reviewed.jsonl` derivative was created with 275,900 records and SHA-256 `58bab23c005073eca42a58f08994fa696e71db266f97e997134772d318f59423`, exactly matching the previously committed reviewed audit artifact. The validation file remained unchanged at 5,591 records. Re-running `novara.data.audit` against the reviewed derivative produced zero surfaced near-duplicate candidates in the 10,000-record sample, zero cross-split exact duplicates, zero group leakage, no missing provenance, and `passed=true`.

**WP 1 is complete for the single surfaced candidate and reproducible on the bounded sample.** The near-duplicate search remains sample-bounded and is not a guarantee that the full corpus contains no other near-duplicates. The candidate was train/train, not train/validation leakage. See `docs/reports/indiccorp_near_duplicate_reproduction.md` and `docs/reports/indiccorp_v2_sample_4m_x5_reviewed_quality_audit_reproduced.json`.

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
- `tests/test_source_rights_manifest.py`: fail-closed manifest assertion passed.
- Python compilation passed for the updated builder and focused tests.
- The full repository suite could not be run in this current sandbox because its Python interpreter lacks `pytest` and `numpy`; `unittest discover` also reports import errors for suites requiring those dependencies. Do not interpret the focused pass as a full-suite pass.

## Next execution gates

1. Expand near-duplicate analysis beyond the existing 10,000-record sample if a full-corpus guarantee is required; the surfaced pair has already been reproduced and resolved.
2. Obtain publisher/source-owner clarification where rights scope is ambiguous; do not manufacture approvals.
3. Verify the candidate English/Hinglish/code sources at the individual work/repository/source level.
4. Re-run full quality, privacy, deduplication, provenance and benchmark-contamination checks with pinned evaluation manifests.
5. Only then create a non-empty, versioned train/validation snapshot from exact approved source revisions.