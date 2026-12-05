"""Read-only environment preflight for the planned TorchTitan/NOVARA integration.

This module does not start training, download data, provision compute, or bypass
NOVARA's dataset-rights and human-review admission gates.
"""
from __future__ import annotations

import argparse
import importlib.util
import json
from pathlib import Path

import torch

from ..config import NovaraConfig
from ..model import NovaraModel
from ..tokenizer import NovaraTokenizer, validate_tokenizer_config


def inspect(config_path: str, tokenizer_path: str) -> dict:
    config = NovaraConfig.from_json(config_path)
    tokenizer = NovaraTokenizer(tokenizer_path)
    tokenizer_identity = validate_tokenizer_config(tokenizer, config)
    model = NovaraModel(config)
    titan_available = importlib.util.find_spec("torchtitan") is not None
    cuda_available = torch.cuda.is_available()

    blockers = []
    if not titan_available:
        blockers.append("TorchTitan is not installed in this Python environment.")
    if not cuda_available:
        blockers.append("No CUDA GPU is visible; production GPU training cannot start.")
    if model.parameter_count() < 1:
        blockers.append("Model parameter count is invalid.")

    return {
        "schema_version": 1,
        "status": "environment_ready_for_next_integration_tests" if not blockers else "blocked",
        "training_started": False,
        "model": config.to_dict(),
        "parameter_count": model.parameter_count(),
        "tokenizer": tokenizer_identity,
        "runtime": {
            "python_torch": torch.__version__,
            "cuda_available": cuda_available,
            "cuda_version": torch.version.cuda,
            "gpu_name": torch.cuda.get_device_name(0) if cuda_available else None,
            "torchtitan_installed": titan_available,
        },
        "blockers": blockers,
        "note": (
            "Passing this environment check does not prove that a NOVARA TorchTitan "
            "model recipe exists or that dataset governance has been approved."
        ),
    }


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--config", default="configs/novara-base-42m.json")
    parser.add_argument("--tokenizer", default="tokenizers/novara_native_32k.json")
    parser.add_argument("--report", default=None)
    args = parser.parse_args()

    report = inspect(args.config, args.tokenizer)
    rendered = json.dumps(report, indent=2, ensure_ascii=False)
    print(rendered, flush=True)
    if args.report:
        path = Path(args.report)
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(rendered + "\n", encoding="utf-8")
    if report["status"] == "blocked":
        raise SystemExit(2)


if __name__ == "__main__":
    main()
