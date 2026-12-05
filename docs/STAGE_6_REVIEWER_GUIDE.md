# NOVARA Stage 6 — Human duplicate-review protocol

This procedure is for a qualified human reviewer. AI triage labels and similarity scores are advisory and must never be copied into a final decision without inspecting both complete records and their source context.

## Required per-candidate fields

Update the matching object in `docs/reports/indiccorp_near_duplicate_review_register.json`:

- `status`: `reviewed`
- `decision`: `retain_both`, `drop_a`, or `drop_b`
- `reason`: a specific explanation grounded in both complete records
- `reviewer`: reviewer name or stable professional identifier
- `reviewed_on`: ISO date (`YYYY-MM-DD`)
- `review_evidence_url`: HTTPS link to the review evidence or controlled review record
- `review_language`: language actually reviewed
- `reviewer_qualification`: relevant language/context qualification
- `reviewer_attestation`: include the exact sentence: "I reviewed both complete source records and their context."

Do not invent reviewer identities, evidence links, language qualifications, or dates. Keep both records when factual values, word boundaries, or meaning differ. A drop decision must identify the duplicate and explain why removal preserves meaning and provenance.

## Validate before dataset reconciliation

```bash
python -m novara.data.review_signoff docs/reports/indiccorp_near_duplicate_review_register.json
```

The validator exits non-zero until all 314 candidates have valid human attestations. It checks completeness and structure; it cannot authenticate the reviewer or judge linguistic correctness. A project maintainer must verify the reviewer and evidence independently.

## Current state

The current register contains AI-assisted triage but zero final human adjudications. Do not mark WP1 complete until the validator passes and the full-split audit is rerun against the resulting dataset.
