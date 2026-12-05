# docs/reports/stage2_work3_4_collection_report.md

# AM NOVARA — Mega Stage 2 Work 3 + 4 Collection Report

Date: 2026-12-05

**Status: collection and first-pass technical audit complete. This is not legal clearance. All newly collected third-party records remain quarantined until source-level rights review is complete.**

## Collected candidates

| Dataset | Acquired records | Technical selection | Rights status |
|---|---:|---|---|
| Common Pile Project Gutenberg | 79 English works | English + Public Domain metadata from first 100 rows | Quarantined; per-record metadata may be inaccurate |
| HinGE | 4,795 Roman Hinglish variants | Human-generated field only; WAC/PAC excluded | CC-BY-4.0 declared; IITB source terms pending |
| PHINC | 13,669 Roman Hinglish sentences | Sentence field; short rows and duplicates removed | CC-BY-4.0 declared; social-media rights/privacy review pending |
| code-valid | 500 Python files | Permissive-license allowlist; one file per repo; duplicate/test/generated filters | Candidate only; repository license/snapshot verification pending |

**Combined:** 18,464 Hinglish records, 500 Python code files, and 79 English text candidates. The Hinglish sample has zero exact duplicate texts within or across these two source files.

## Source and rights decisions

- **English:** Common Pile Project Gutenberg revision `01dc90a5002f8977c7fb03a372c14bca29c65cf1`. The 79 rows carry `Public Domain` metadata, but the source card explicitly warns that per-record license metadata can be inaccurate. Direct individual-book retrieval timed out during this batch. Keep every record quarantined until the original Project Gutenberg record and applicable jurisdiction are checked.
- **HinGE:** revision `e25a10382d9adb77f3a4f03b721fbd0a43c0de4c`, 1,976 source rows. Only the human-generated Roman Hinglish field was selected. The card declares CC-BY-4.0, but the English/Hindi source corpus is identified as IITB English-Hindi parallel data; upstream rights must be confirmed.
- **PHINC:** revision `44b5471df75e508b9d6fcdbcc93df04bb1e84056`, 13,738 source rows. 13,669 rows retained after short-row and exact-dedup filters. The card declares CC-BY-4.0; source text originates from social media, so original rights, privacy and moderation review remain required.
- **Code:** code-valid revision head `13d6991eab2b0ea535775b133d2565b8c3f31fc7`, 1,000 rows scanned and 500 retained from 500 distinct repositories. License counts: `mit` 268, `apache-2.0` 129, `bsd-3-clause` 73, `bsd-2-clause` 21, `unlicense` 5, `isc` 2, `cc0-1.0` 2. The source card says licenses are repository-level, not per-file, and no repository snapshot date is available. Dataset-server rows were head-checked before and after; they do not support historical revision selection. Keep the sample quarantined until upstream licenses and source snapshots are verified.

The Stack was not ingested: it is gated and its terms require respecting each original repository license, preserving provenance, and keeping to the maintainers' latest usable release/opt-out state.

## Quality and privacy checks

- All four artifacts have SHA-256 digests in `stage2_work3_4_collection_report.json`.
- HinGE: 4,795 unique text hashes. PHINC: 13,669 unique text hashes. No exact duplicates across these two sources in this bounded intake.
- PHINC/HinGE text and translation fields were scrubbed for email addresses, social handles, URLs and long digit sequences. The post-scrub pattern checks found zero matches. This is not a complete privacy audit; named entities and indirect identifiers may remain.
- Code sample: 500 unique text hashes and 500 unique repositories; only the explicit permissive-license allowlist was retained.
- English sample: 79 unique documents, about 18.29 million characters; the first-100-row slice is not representative and remains quarantined.

## Artifact locations

Raw candidate files are stored under `data/raw/stage2_work3_4/` and are intentionally excluded from Git. The reproducible collector is `src/novara/data/collect_stage2_work3_4.py`. The committed JSON report records row counts, source revisions, artifact hashes, selection rules and rights caveats.

## What this does not mean

No candidate has blanket legal clearance. No final training corpus was merged or frozen. No tokenizer retraining or model training was performed. Work 5 must merge only sources that pass source-level approval; unresolved sources stay quarantined.