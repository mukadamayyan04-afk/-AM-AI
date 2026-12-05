# Sangraha Candidate — Execution Status

Updated: 2026-12-05

## Verified external facts

- The official Hugging Face dataset card declares CC-BY-4.0 and describes three separate components: Verified, Unverified, and Synthetic.
- The Verified component is described as human-verified website text, OCR from Indic PDFs, and transcribed audio/video. This does not by itself establish rights in every underlying work.
- The current Hugging Face listing reports approximately 218 GB for the Verified tree; the English partition alone is approximately 29.9 GB. A full mirror is not a practical first step in a short Colab session.
- NOVARA's existing source registry records Sangraha as a candidate, not an approved source. Its current intake note says the revision is not yet considered pinned for data admission.

## Work completed in this update

- Added `scripts/colab_sangraha_candidate_probe.py`.
- The script streams a bounded sample (default 1,000 records each from Hindi, Marathi, and English), preserves raw row fields, records the requested source revision, and writes per-file SHA-256 hashes plus a probe report.
- The script intentionally does not normalize, deduplicate, tokenize, create training splits, or mark rights/training approval. This prevents a sample from being misrepresented as a cleared training corpus.
- The script was committed and fetched back from GitHub to verify its contents.

## Three pending gates — honest status

### 1. Data import / sample probe
**Prepared, not executed.** This repository connector can commit source code but cannot run the user's Colab runtime. The probe must be executed in Colab; the output hashes and actual row schema must then be reviewed. No Sangraha records are currently present in this repository as a result of this change.

### 2. Rights approval
**Blocked — no authorized approval exists.** `data/rights_approvals.json` currently has an empty approvals array. The dataset-card CC-BY-4.0 label is not sufficient to attest to rights for scraped websites, OCR documents, and transcribed third-party works, or to model-weight distribution. Only a qualified/authorized rights reviewer or source owner can supply the required evidence and approval. Do not fabricate an approval entry.

### 3. Pretraining
**Blocked by design.** The pretraining launcher requires an exact source/revision approval, a schema-v3 dataset manifest, matching file hashes and counts, full-corpus split/leakage/near-duplicate audit, and a CUDA runtime. None of these are created by the bounded probe. No production pretraining has started and no checkpoint is claimed.

## Next execution command (Colab)

After cloning the repository and installing `datasets`, run:

```bash
python scripts/colab_sangraha_candidate_probe.py --per-language 1000
```

Inspect `data/candidate_samples/sangraha_verified/probe_report.json` and the raw sample files. Treat all records as quarantined candidate material until source-level provenance and rights review is complete.

## Decision

IndicCorp remains excluded. Sangraha Verified remains a candidate only. No production dataset is approved, no training has started, and no model release readiness is claimed.
