"""Synthetic throughput and memory benchmark; does not train on user data."""
import argparse
import json
import time
import torch
from ..config import NovaraConfig
from ..model import NovaraModel

def benchmark(config: NovaraConfig, batch_size=1, steps=3, device_name="auto", amp="auto"):
    if batch_size < 1 or steps < 1:
        raise ValueError("batch_size and steps must be positive")
    if device_name == "cuda" and not torch.cuda.is_available():
        raise RuntimeError("CUDA was explicitly requested but is unavailable")
    device = torch.device("cuda" if device_name == "auto" and torch.cuda.is_available()
                          else ("cuda" if device_name == "cuda" else "cpu"))
    model = NovaraModel(config).to(device).train()
    optimizer = torch.optim.AdamW(model.parameters(), lr=1e-4)
    dtype = None
    if amp in {"auto", "bf16"} and device.type == "cuda" and torch.cuda.is_bf16_supported():
        dtype = torch.bfloat16
    elif amp in {"auto", "fp16"} and device.type == "cuda":
        dtype = torch.float16
    if device.type == "cuda":
        torch.cuda.reset_peak_memory_stats(device)
    tokens = torch.randint(0, config.vocab_size, (batch_size, config.max_seq_len), device=device)
    timings = []
    for index in range(steps + 1):
        optimizer.zero_grad(set_to_none=True)
        start = time.perf_counter()
        with torch.autocast(device_type=device.type, dtype=dtype or torch.float32, enabled=dtype is not None):
            loss = model(tokens, torch.roll(tokens, shifts=-1, dims=1)).loss
        loss.backward(); optimizer.step()
        if device.type == "cuda":
            torch.cuda.synchronize()
        elapsed = time.perf_counter() - start
        if index:
            timings.append(elapsed)
    total_tokens = batch_size * config.max_seq_len * steps
    return {"device": str(device),
        "gpu_name": torch.cuda.get_device_name(device) if device.type == "cuda" else None,
        "parameter_count": model.parameter_count(), "batch_size": batch_size,
        "sequence_length": config.max_seq_len, "measured_steps": steps,
        "mean_step_seconds": sum(timings) / len(timings),
        "tokens_per_second": total_tokens / sum(timings),
        "peak_cuda_memory_mb": torch.cuda.max_memory_allocated(device) / 1048576 if device.type == "cuda" else None,
        "data_kind": "synthetic_random_tokens",
        "training_status": "benchmark_only_no_corpus_pretraining"}

def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--config", default="configs/novara-base-42m.json")
    parser.add_argument("--batch-size", type=int, default=1)
    parser.add_argument("--steps", type=int, default=3)
    parser.add_argument("--device", choices=["auto", "cpu", "cuda"], default="auto")
    parser.add_argument("--amp", choices=["auto", "none", "bf16", "fp16"], default="auto")
    parser.add_argument("--output")
    args = parser.parse_args()
    result = benchmark(NovaraConfig.from_json(args.config), args.batch_size, args.steps, args.device, args.amp)
    rendered = json.dumps(result, indent=2); print(rendered)
    if args.output:
        from pathlib import Path
        path = Path(args.output); path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(rendered + "\n", encoding="utf-8")

if __name__ == "__main__":
    main()