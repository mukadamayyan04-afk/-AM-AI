# IndicCorp v2 — Work 5 Rights Follow-up

**Review date:** 2026-12-05  
**NOVARA source ID:** `ai4bharat-indiccorp-v2`  
**Pinned dataset revision:** `2d7285e6ce14fdb3fb2449c9f89427b9f582ac3f`  
**Decision:** HOLD — do not admit the current bounded sample to the final training corpus.

## What the primary sources say

1. **Pinned IndicCorp v2 dataset card.** The README at the exact revision above says datasets created as part of the work are released under CC0-1.0. It identifies the repository as the pretraining data for the ACL 2023 paper.
   - https://huggingface.co/datasets/ai4bharat/IndicCorpV2/blob/2d7285e6ce14fdb3fb2449c9f89427b9f582ac3f/README.md
2. **AI4Bharat's IndicCorp corpus page.** It says IndicCorp was developed by discovering and scraping thousands of web sources, primarily news, magazines and books. Its page-level License section states CC-BY-NC-4.0 for IndicCorp.
   - https://indicnlp.ai4bharat.org/corpora/
3. **ACL 2023 paper record.** It confirms the IndicCorp v2 corpus as part of the published work, but the bibliographic record does not resolve individual source rights.
   - https://aclanthology.org/2023.acl-long.693/

## Important scope distinction

The CC-BY-NC-4.0 statement is on the general IndicCorp page, which does not explicitly say it governs the later IndicCorp v2 dataset revision. This audit therefore does **not** assert that CC-BY-NC-4.0 applies to v2. Conversely, the v2 CC0 declaration does not, by itself, prove that every scraped third-party work was licensed to the publisher for unrestricted downstream model training or distribution.

This is a version/scope and underlying-source provenance question. It should not be resolved by guessing which page overrides the other.

## Required next action

Before the pinned sample can be admitted to NOVARA's final corpus, obtain written clarification from AI4Bharat covering:

- Whether CC0 applies to the exact v2 revision `2d7285e6ce14fdb3fb2449c9f89427b9f582ac3f`.
- Whether that declaration is intended to cover downstream LLM pretraining and distribution of trained model weights.
- What rights basis applies to the scraped news, magazine, book and other source text, and whether the publisher has authority to make the stated declaration for those materials.
- Any source exclusions, attribution, non-commercial, takedown or redistribution conditions that NOVARA must preserve.

Until that evidence is obtained and reviewed, keep the existing 275,901 prepared training records and 5,591 validation records out of the final corpus approval register. They may remain quarantined for reproducible technical experiments only; do not label them legally cleared.

## Current approval-register result

`data/rights_approvals.json` remains empty for this source. No `approved_for_training` entry was created. Corpus v0.1.0 remains empty by design.

## Conclusion

**IndicCorp v2 is not approved for Work 5 at this time.** The publisher's CC0 declaration is documented, but the separate IndicCorp page's CC-BY-NC statement and the web-scraped origin require a clear version-specific and source-rights answer. This is technical risk triage, not legal advice or a legal opinion.