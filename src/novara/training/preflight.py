"""Hardware and configuration preflight for NOVARA training."""
import argparse
import json
import platform
import torch
from ..config import NovaraConfig
from ..model import NovaraModel

def inspect_training_environment(config: NovaraConfig) -> dict:
    model = NovaraModel(config)
    params = model.parameter_count()
    del model
    cuda = torch.cuda.is_available()
    devices = []
    if cuda:
        for index in range(torch.cuda.device_count()):
            props = torch.cuda.get_device_properties(index)
            devices.append({"index": index, "name": props.name,
                "total_memory_bytes": props.total_memory,
                "bf16_supported": bool(torch.cuda.is_bf16_supported()),
                "compute_capability": f"{props.major}.{props.minor}"})
    optimizer_bytes = params * 16
    return {
        "model_name": config.model_name, "parameter_count": params,
        "parameter_count_millions": round(params / 1_000_000, 3),
        "config": config.to_dict(),
        "runtime": {"python": platform.python_version(), "pytorch": torch.__version__,
            "cuda_available": cuda, "cuda_version": torch.version.cuda, "devices": devices},
        "memory_estimates": {
            "fp32_parameters_gradients_adamw_bytes": optimizer_bytes,
            "fp32_parameters_gradients_adamw_gib": round(optimizer_bytes / (1024 ** 3), 3),
            "activation_memory": "Additional; depends on batch size, sequence length, kernels and checkpointing.",
            "note": "Excludes activations, temporary buffers, allocator overhead and dataloader memory."},
        "ready_for_gpu_training": cuda,
        "tokenizer_gate": "A tokenizer with exactly config.vocab_size entries is required before text pretraining."
    }

def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--config", default="configs/novara-base-42m.json")
    parser.add_argument("--require-cuda", action="store_true")
    parser.add_argument("--output")
    args = parser.parse_args()
    result = inspect_training_environment(NovaraConfig.from_json(args.config))
    rendered = json.dumps(result, indent=2)
    print(rendered)
    if args.output:
        from pathlib import Path
        path = Path(args.output); path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(rendered + "\n", encoding="utf-8")
    if args.require_cuda and not result["runtime"]["cuda_available"]:
        raise SystemExit("CUDA is unavailable: refusing to mark GPU preflight as passed.")

if __name__ == "__main__":
    main()