# NOVARA Stage 6 — final release evidence contract

A release manifest is an evidence index, not a claim that work occurred. A release is valid only when the manifest references existing files with matching SHA-256 values.

Required top-level fields:

- `schema_version: 1`
- `base_checkpoint`, `sft_checkpoint`, `tokenizer`: objects with `path` and `sha256`
- `baseline_evaluation`, `sft_evaluation`: paths to checkpoint evaluation reports
- `full_test_suite`: `passed: true` plus a report path
- `data_gates`: `duplicate_review_passed`, `pretraining_rights_passed`, `sft_rights_passed`, `pretraining_manifest`, and `sft_manifest`
- `training_run_reports`: base and SFT run-report paths

Validate with:

```bash
python -m novara.evaluation.release_gate path/to/release-manifest.json
```

The validator checks file hashes, shared benchmark identity, report-to-checkpoint identity and explicit passing gates. It does not authenticate publisher permissions or human reviewers; those attestations require independent verification. Do not put model weights or private dataset files in Git.
