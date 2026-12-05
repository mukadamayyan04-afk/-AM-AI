# docs/reports/dataset_source_rights_audit.md

# AM NOVARA — Dataset Licensing & Source-Rights Audit

Audit date: 2026-12-05  
Scope: every third-party dataset currently listed in `data/sources.json`, plus the previously proposed Project Gutenberg English candidate.

> This is a technical provenance and license-risk audit, not legal advice or a legal opinion. A dataset-card license tag may cover the dataset packaging or publisher-created materials without granting rights to every underlying text record. Training inclusion remains fail-closed when source rights are unclear.

## Decision summary

| Source | Publisher / upstream declaration | Underlying-content assessment | NOVARA decision |
|---|---|---|---|
| AI4Bharat IndicCorp v2 | Exact pinned v2 card declares CC0-1.0 for datasets created as part of the work. | Official AI4Bharat IndicCorp page separately describes scraped web sources and states CC-BY-NC-4.0 at page level; it does not explicitly identify v2. This creates a version/scope ambiguity, while individual underlying source rights also remain unverified. | **Hold from final training corpus** pending written publisher clarification for this exact v2 revision and underlying-source rights review. |
| SmallScale Simple-Stories-Eng-Hin | Existing pinned intake metadata says MIT. | Exact pinned README and independent generation/source lineage were not retrievable in this audit session. MIT metadata alone is insufficient to establish the rights of every generated/translated story. | **Hold from new training ingestion** until pinned card, authorship and generation lineage are archived and checked. Existing bounded pilot remains quarantined from any release claim. |
| AI4Bharat Sangraha — Verified | Hub card shows CC-BY-4.0. | Card describes scraped websites, OCR from PDFs and transcribed videos/podcasts/movies/courses. Publisher license does not by itself establish third-party rights in those source works. | **Blocked pending source-level clearance and attribution mapping.** |
| AI4Bharat Sangraha — Unverified | Same repository-level CC-BY-4.0 tag. | Component is drawn from existing multilingual corpora; upstream licenses vary or may be unclear. | **Do not ingest** until every upstream corpus is identified and approved. |
| AI4Bharat Sangraha — Synthetic | Same repository-level CC-BY-4.0 tag. | English Wikimedia content is translated and transliterated. Underlying Wikimedia item licenses and translation/ShareAlike obligations need record-level review. | **Do not ingest** until item-level licenses and obligations are mapped. |
| AI4Bharat BPCC — Mined / seed / back-translation | BPCC card says CC0 applies to packaging; it explicitly says publisher does not own the extracted text. | Underlying NLLB, Samanantar, ILCI, MASSIVE and other source corpora retain their own rights questions. | **Blocked from blanket approval**; review each component's original terms. |
| AI4Bharat BPCC — H-Wiki / H-Daily | Card lists CC-BY-4.0 for these newly added seed corpora. | Need underlying item-level source/license and attribution information. | **Conditional; not approved for current intake.** |
| AI4Bharat BPCC — IN-22 | Card lists CC-BY-4.0. | This is an evaluation/test set, not training data. | **Excluded from all training splits** to prevent benchmark contamination. |
| Indic HPLT v2 community mirror | Mirror declares CC0-1.0; upstream HPLT v3 states CC0 applies to packaging. | HPLT explicitly says it does not own the extracted web text. Source material comes from Common Crawl and Internet Archive web crawls; it also places compliance responsibility on users and provides a takedown process. | **Conditional candidate only, not legally cleared.** Keep URL/crawl provenance and PII/takedown controls; exclude records with unresolved provenance or privacy flags. |
| Common Pile Project Gutenberg filtered | Dataset includes English books marked public domain by supplied metadata. | Its own card warns that license laundering and inaccurate metadata can misclassify some records. Public-domain status varies by jurisdiction and work. | **Hold; no records imported.** Verify each work before inclusion. |

## Primary evidence reviewed

### IndicCorp v2
- Official card: https://huggingface.co/datasets/ai4bharat/IndicCorpV2
- Exact pinned v2 card states that datasets created as part of the work are CC0-1.0. This is a publisher declaration, not proof that all third-party source text is owned or waivable by the publisher.
- Official AI4Bharat IndicCorp corpus page says IndicCorp was developed by scraping thousands of web sources, primarily news, magazines and books, and its page-level License section states CC-BY-NC-4.0. The page does not explicitly identify IndicCorp v2, so this audit does **not** assume that CC-BY-NC-4.0 governs the v2 revision. However, the difference in version/scope must be clarified by the publisher before v2 is admitted to a final corpus.
- Existing NOVARA sample is pinned to revision `2d7285e6ce14fdb3fb2449c9f89427b9f582ac3f`.
- Evidence: pinned v2 README `https://huggingface.co/datasets/ai4bharat/IndicCorpV2/blob/2d7285e6ce14fdb3fb2449c9f89427b9f582ac3f/README.md`; official IndicCorp page `https://indicnlp.ai4bharat.org/corpora/`; ACL 2023 paper record `https://aclanthology.org/2023.acl-long.693/`.
- Decision updated 2026-12-05: keep the bounded sample quarantined. Request written confirmation that CC0 applies to this exact v2 revision and intended model-training/distribution use, plus source-level rights/provenance information or a clear publisher permission covering underlying scraped works. This is technical risk triage, not a legal conclusion.

### Sangraha
- Official card: https://huggingface.co/datasets/ai4bharat/sangraha
- Hub shows CC-BY-4.0 and separates Verified, Unverified and Synthetic components.
- Verified contains website scraping, OCR and transcriptions; Unverified is derived from existing multilingual corpora; Synthetic is translated/transliterated Wikimedia English.
- A single repository license must not be used to flatten these three source classes into one approval.

### BPCC
- Official card: https://huggingface.co/datasets/ai4bharat/BPCC
- Card's component license table lists CC0 for several mined/seed/back-translation packages, CC-BY-4.0 for BPCC-H-Wiki, BPCC-H-Daily and IN-22, and MIT for model checkpoints.
- The card explicitly states that AI4Bharat does not own the extracted text and licenses the packaging. Packaging license is not underlying-text clearance.

### Hinglish candidates — HinGE and PHINC
- HinGE card: https://huggingface.co/datasets/LingoIITGN/HinGE
- Official IITB English-Hindi corpus page: https://www.cfilt.iitb.ac.in/iitb_parallel/
- HinGE declares CC-BY-4.0 and identifies IITB English-Hindi parallel sentences as the source. The official IITB page declares CC-BY-NC-4.0 and states that corpora compiled from other sources retain their respective licenses. Therefore the HinGE wrapper declaration does not by itself resolve upstream non-commercial and component-level obligations. Keep the retained human-generated Hinglish field quarantined pending source/derivative review.
- PHINC card: https://huggingface.co/datasets/LingoIITGN/PHINC
- PHINC declares CC-BY-4.0 and describes 13,738 Hinglish-English pairs as a social-media code-mixed corpus. Its card's disclaimer notes limited safety measures. Original post provenance, contributor/annotation rights, privacy and content moderation remain separate review requirements. Keep it quarantined.

### Indic HPLT v2 and upstream HPLT v3
- Community mirror: https://huggingface.co/datasets/ashtok897/indic-hplt-v2
- Upstream terms: https://hplt-project.org/datasets/v3.0
- Mirror card declares CC0-1.0 and says it inherits terms from HPLT v3.
- HPLT v3 says the source text is extracted from Common Crawl and Internet Archive web crawls, that HPLT does not own the text, and that CC0 applies to the packaging. HPLT also states users are responsible for compliance with applicable law and describes notice/takedown.
- Therefore the previous manifest label `Unverified` was incomplete: the packaging declaration is now verified, but underlying text rights remain conditional.

### Common Pile Project Gutenberg
- Filtered card: https://huggingface.co/datasets/common-pile/project_gutenberg_filtered
- The card itself warns of possible license laundering and inaccurate public-domain metadata.
- No records have been imported into NOVARA.

### Simple-Stories-Eng-Hin
- Dataset: https://huggingface.co/datasets/SmallScale/Simple-Stories-Eng-Hin
- Pinned revision used by NOVARA pilot: `ddaf1f20ae85a6d72adcc1b32e14f98ab4c13a0a`.
- Existing project metadata records MIT and describes Hindi as a translation of English stories.
- The exact pinned README and independent generation/source lineage could not be re-fetched during this audit. Do not promote it to approved status based solely on the metadata field.

## Mandatory intake controls

1. Preserve source ID, immutable revision, original URL, retrieval date, file hashes, license declaration, upstream source and transformation history for every record.
2. Preserve attribution fields and license URL for all CC-BY content; if shared, provide appropriate credit, link the license and indicate modifications.
3. Keep scraped, OCR, transcribed, translated, synthetic, web-crawled and naturally authored content in separate provenance classes.
4. Exclude IN-22 and all evaluation/test material from training.
5. Keep HPLT crawl URLs, crawl identifiers, timestamps and available PII annotations; support source takedown and reprocessing.
6. Do not ingest sources with missing, conflicting or unclear terms. Never infer rights from a repository MIT/CC0 tag alone.
7. Before public/commercial release, obtain qualified legal review for the chosen jurisdictions and intended use.

## Final Work 2 outcome

**Technical audit and intake decisions are complete.** No source received blanket legal clearance. IndicCorp v2 is now held from the final corpus pending publisher clarification of the CC0/version scope and underlying source rights; HPLT packaging terms are verified but underlying rights remain conditional; Sangraha, BPCC and Simple-Stories remain gated as detailed above. Project Gutenberg remains a candidate only. Training data ingestion must obey these decisions.

This work item is complete as a documented source-rights triage and fail-closed intake policy. It does not mean every source is legally cleared for model training or release.