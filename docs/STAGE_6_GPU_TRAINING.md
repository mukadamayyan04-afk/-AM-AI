# NOVARA Stage 6 — GPU training environment

## Supported path

- CUDA container: `Dockerfile.cuda` (PyTorch 2.6.0, CUDA 12.4 runtime image, NumPy 2.2.6).
- Host prerequisites: compatible NVIDIA GPU, working NVIDIA driver, Docker and NVIDIA Container Toolkit.
- Local container preflight:

```bash
docker build -f Dockerfile.cuda -t am-novara:cuda .
docker run --rm --gpus all -v "$PWD/runs:/workspace/novara/runs" am-novara:cuda
```

The container command only runs strict CUDA preflight. It does not start training or bypass the dataset/right/duplicate gates.

## GitHub Actions option

Register a trusted self-hosted Linux x64 runner with labels `gpu` and `cuda`, an NVIDIA driver, PyTorch 2.6.0 CUDA runtime and access to the repository. Then run the manual `NOVARA GPU preflight` workflow. The workflow is intentionally not scheduled on GitHub-hosted CPU runners.

## Training remains gated

Only after all dataset approvals, all 314 human review decisions, full-split audits and a final frozen corpus manifest pass should the 42M training launcher be run. Keep checkpoints and raw corpora out of Git; store them in controlled artifact storage and record their SHA-256 hashes in the run report.
