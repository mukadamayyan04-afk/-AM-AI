"""Reproducible held-out evaluation and inference profiling for NOVARA."""
import argparse
import hashlib
import json
import math
import time
from pathlib import Path

import torch

from ..config import NovaraConfig
from ..model import NovaraModel
from ..tokenizer import NovaraTokenizer
from .checkpoint import load_checkpoint
from .engine import TokenStream, estimate_loss
from .generate import generate


def sha256_file(path):
    h = hashlib.sha256()
    with Path(path).open("rb") as stream:
        for block in iter(lambda: stream.read(1024 * 1024), b""):
            h.update(block)
    return h.hexdigest()


def evaluate_checkpoint(checkpoint, tokenizer_path, eval_bin, batch_size=4, batches=50,
                        profile_steps=20, prompt="NOVARA", max_new_tokens=32,
                        eval_manifest=None, output_path=None):
    if min(batch_size, batches, profile_steps, max_new_tokens) < 1:
        raise ValueError("batch_size, batches, profile_steps and max_new_tokens must be positive")
    device = torch.device("cuda" if torch.cuda.is_available() else "cpu")
    payload = torch.load(checkpoint, map_location="cpu", weights_only=False)
    config = NovaraConfig(**payload["config"])
    tokenizer = NovaraTokenizer(tokenizer_path)
    if tokenizer.vocab_size != config.vocab_size:
        raise ValueError("Tokenizer vocabulary does not match checkpoint config")
    stored_identity = payload.get("tokenizer_metadata")
    if stored_identity is not None and stored_identity != tokenizer.metadata():
        raise ValueError("Checkpoint tokenizer identity does not match evaluation tokenizer")
    model = NovaraModel(config).to(device)
    load_checkpoint(checkpoint, model, map_location=device, restore_random=False,
                    expected_tokenizer_metadata=stored_identity if stored_identity else None)
    stream = TokenStream(eval_bin, device, config.vocab_size)
    amp_dtype = torch.bfloat16 if device.type == "cuda" and torch.cuda.is_bf16_supported() else None
    loss = estimate_loss(model, stream, batch_size, config.max_seq_len, batches, device, amp_dtype)
    ids_list = tokenizer.encode(prompt) or [tokenizer.bos_token_id]
    ids_list = ids_list[-config.max_seq_len:]
    ids = torch.tensor([ids_list], dtype=torch.long, device=device)
    model.eval()
    if device.type == "cuda":
        torch.cuda.reset_peak_memory_stats(device)
        torch.cuda.synchronize()
    sample_ids = generate(model, ids.clone(), max_new_tokens=min(max_new_tokens, config.max_seq_len - ids.shape[1]), top_k=20)
    if device.type == "cuda":
        torch.cuda.synchronize()
    start = time.perf_counter()
    generated = 0
    for _ in range(profile_steps):
        result = generate(model, ids.clone(), max_new_tokens=min(max_new_tokens, config.max_seq_len - ids.shape[1]), top_k=20)
        generated += result.shape[1] - ids.shape[1]
    if device.type == "cuda":
        torch.cuda.synchronize()
    elapsed = time.perf_counter() - start
    result = {
        "schema_version": 2,
        "checkpoint": str(checkpoint), "checkpoint_sha256": sha256_file(checkpoint),
        "tokenizer": str(tokenizer_path), "tokenizer_identity": tokenizer.metadata(),
        "eval_stream": str(eval_bin), "eval_stream_sha256": sha256_file(eval_bin),
        "eval_manifest": str(eval_manifest) if eval_manifest else None,
        "eval_manifest_sha256": sha256_file(eval_manifest) if eval_manifest else None,
        "device": str(device), "parameter_count": model.parameter_count(),
        "eval_loss": loss, "perplexity": math.exp(min(20, loss)),
        "generation_tokens_per_second": generated / max(elapsed, 1e-9),
        "generation_latency_seconds_per_run": elapsed / profile_steps,
        "generated_tokens_total": generated, "profile_steps": profile_steps,
        "peak_cuda_memory_mb": torch.cuda.max_memory_allocated(device) / 1048576 if device.type == "cuda" else None,
        "sample": tokenizer.decode(sample_ids[0].tolist()),
        "eval_tokens_per_batch": batch_size * config.max_seq_len,
        "limitations": "Single held-out stream and local hardware profile; not a broad capability or safety benchmark."
    }
    if output_path:
        out = Path(output_path)
        out.parent.mkdir(parents=True, exist_ok=True)
        out.write_text(json.dumps(result, indent=2, ensure_ascii=False), encoding="utf-8")
    return result


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--checkpoint", required=True); p.add_argument("--tokenizer", required=True)
    p.add_argument("--eval-bin", required=True); p.add_argument("--eval-manifest")
    p.add_argument("--batch-size", type=int, default=4); p.add_argument("--batches", type=int, default=50)
    p.add_argument("--profile-steps", type=int, default=20); p.add_argument("--prompt", default="NOVARA")
    p.add_argument("--max-new-tokens", type=int, default=32); p.add_argument("--output", default="evaluation/metrics.json")
    a = p.parse_args()
    result = evaluate_checkpoint(a.checkpoint, a.tokenizer, a.eval_bin, a.batch_size, a.batches,
                                 a.profile_steps, a.prompt, a.max_new_tokens, a.eval_manifest, a.output)
    print(json.dumps(result, indent=2, ensure_ascii=False))


if __name__ == "__main__":
    main()