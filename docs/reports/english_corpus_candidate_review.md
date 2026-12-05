# docs/reports/english_corpus_candidate_review.md

# AM NOVARA — English Corpus Candidate Review

Review date: 2026-12-05

## Candidate: Project Gutenberg English subset via Common Pile

Candidate mirror: https://huggingface.co/datasets/Amit-Vikramaditya/pretrain-gutenberg

Upstream source: https://huggingface.co/datasets/common-pile/project_gutenberg_filtered

The candidate card describes this as an unmodified copy of the Common Pile Project Gutenberg filtered set, pinned upstream to source commit `3cdf687`. It states that records are Project Gutenberg English books marked public domain by the source and includes record metadata such as language, license, provenance, title and source URL.

### Why it is a candidate

- English-only book text adds natural English coverage missing from the current IndicCorp sample.
- Record-level metadata can support provenance retention and per-record screening.
- Public-domain works may be usable when the individual work's status is verified for the relevant jurisdiction.

### Risks and intake gate

The upstream Common Pile card explicitly warns that license metadata can be inaccurate and may include misclassified works. A public-domain label in a dataset row is therefore not sufficient by itself. Project Gutenberg public-domain status may also differ by jurisdiction.

**Decision: candidate identified; not yet imported or approved.**

Before ingestion:
1. Pin the mirror's immutable revision and verify that its files match the declared upstream source.
2. Preserve per-record Gutenberg ID/URL, title, author, language, license label and upstream provenance.
3. Verify the public-domain status of sampled individual works, especially publication/author dates and jurisdiction.
4. Exclude any record with missing, conflicting or ambiguous rights metadata.
5. Sample-check headers, OCR artifacts, duplicated works and content quality.
6. Keep the corpus separate from SimpleStories synthetic English until source review and quality checks pass.

## Evidence

- Candidate mirror card: https://huggingface.co/datasets/Amit-Vikramaditya/pretrain-gutenberg
- Upstream Common Pile filtered card and its explicit metadata caveat: https://huggingface.co/datasets/common-pile/project_gutenberg_filtered

No records from this candidate have been added to NOVARA's training corpus as part of this review.