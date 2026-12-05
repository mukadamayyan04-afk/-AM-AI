# TorchTitan integration for AM NOVARA

Status: **preflight scaffold only — not a completed TorchTitan model recipe**.

This directory records the integration boundary and the safe bring-up sequence. NOVARA remains the source of truth for its architecture, tokenizer, dataset governance, and checkpoints.

## What is already true

- NOVARA has its own 41,689,600-parameter decoder-only model and native 32K tokenizer.
- NOVARA has its own pretraining and SFT implementations.
- TorchTitan provides a PyTorch-native training platform with model extension points, pretraining, SFT, and distributed-training facilities.

## What is not yet implemented

- A TorchTitan `BaseModel` / `Decoder` implementation for NOVARA.
- A TorchTitan model registry, flavor builder, and training recipe.
- A numerically tested state-dict adapter between NOVARA and a TorchTitan-native model.
- End-to-end loss-parity and checkpoint round-trip tests.

Do not claim that installing TorchTitan alone trains NOVARA through TorchTitan. Do not replace NOVARA's model, tokenizer, or checkpoint format as a shortcut.

## Bring-up sequence

1. Use a supported Python/PyTorch/CUDA environment and install TorchTitan from its official instructions: https://github.com/pytorch/torchtitan
2. Run the NOVARA environment preflight:
   ```bash
   PYTHONPATH=src python -m novara.training.torchtitan_preflight
   ```
3. Resolve every reported blocker. A CUDA device must be detected before a GPU run can be considered.
4. Complete source-owner rights approvals and qualified human review of all near-duplicate candidates. Do not use a pilot override to label a pilot run as production.
5. Implement NOVARA's TorchTitan model package following TorchTitan's current model-extension guide: https://github.com/pytorch/torchtitan/blob/main/torchtitan/models/README.md
6. Add model-forward parity, gradient parity, checkpoint round-trip, and short convergence tests before enabling a TorchTitan recipe.
7. Only then launch a small, explicitly labelled smoke run, followed by production training after all data and hardware gates pass.

## Important

TorchTitan is software, not a free GPU host. Compute availability, session limits, and cost depend on the environment where it is installed. This scaffold does not start a remote job, provision compute, or bypass NOVARA's pretraining admission checks.
