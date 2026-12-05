"""Evaluate a NOVARA checkpoint against a fixed observable-answer benchmark."""
from __future__ import annotations

import argparse
import hashlib
import json
import math
import random
from pathlib import Path

from .tasks import evaluate_responses, load_cases, write_report


def _sha256(path: str | Path) -> str:
    digest = hashlib.sha256()
    with Path(path).open("rb") as stream:
        for block in iter(lambda: stream.read(1024 * 1024), b""):
            digest.update(block)
    return digest.hexdigest()


def evaluate_runtime(runtime, cases, checkpoint_path, max_new_tokens=96,
                     temperature=1.0, top_k=1, seed=2026):
    """Use a fixed decoding configuration and score generated continuation only."""
    if type(max_new_tokens) is not int or not 1 <= max_new_tokens <= 1024:
        raise ValueError("max_new_tokens must be an integer from 1 to 1024")
    if not isinstance(temperature, (int, float)) or not math.isfinite(temperature) or temperature <= 0:
        raise ValueError("temperature must be a finite positive number")
    if type(top_k) is not int or top_k < 1:
        raise ValueError("top_k must be a positive integer")
    if type(seed) is not int:
        raise ValueError("seed must be an integer")
    random.seed(seed)
    try:
        import torch
    except ImportError:
        torch = None
    if torch is not None:
        torch.manual_seed(seed)
        if torch.cuda.is_available():
            torch.cuda.manual_seed_all(seed)

    def respond(prompt):
        prefix = runtime.prompt_ids(prompt)
        complete = runtime.generate_ids(
            prompt, max_new_tokens=max_new_tokens, temperature=float(temperature),
            top_k=top_k, stop_on_eos=True)
        continuation = complete[len(prefix):]
        return runtime.tokenizer.decode(continuation).strip()

    report = evaluate_responses(cases, respond)
    tokenizer_identity = runtime.tokenizer.metadata()
    report["model_run"] = {
        "checkpoint_sha256": _sha256(checkpoint_path),
        "tokenizer_identity_sha256": hashlib.sha256(json.dumps(
            tokenizer_identity, sort_keys=True, separators=(",", ":")).encode("utf-8")).hexdigest(),
        "device": str(runtime.device),
        "max_new_tokens": max_new_tokens,
        "temperature": float(temperature),
        "top_k": top_k,
        "seed": seed,
        "decoding": "top-k sampling; top_k=1 is greedy except exact-logit ties",
    }
    return report


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--checkpoint", required=True)
    parser.add_argument("--tokenizer", required=True)
    parser.add_argument("--benchmark", default="evaluation/benchmarks/reasoning_v1.jsonl")
    parser.add_argument("--output", required=True)
    parser.add_argument("--device", default="auto")
    parser.add_argument("--max-new-tokens", type=int, default=96)
    parser.add_argument("--temperature", type=float, default=1.0)
    parser.add_argument("--top-k", type=int, default=1)
    parser.add_argument("--seed", type=int, default=2026)
    parser.add_argument("--quantize", action="store_true")
    args = parser.parse_args()

    from ..inference.runtime import NovaraRuntime
    cases = load_cases(args.benchmark)
    runtime = NovaraRuntime(args.checkpoint, args.tokenizer, args.device, args.quantize)
    report = evaluate_runtime(runtime, cases, args.checkpoint, args.max_new_tokens,
                              args.temperature, args.top_k, args.seed)
    write_report(report, args.output)
    print(json.dumps({"output": args.output, "benchmark_sha256": report["benchmark_sha256"],
                      "pass_rate": report["pass_rate"], "passed": report["passed"],
                      "total": report["total"], "model_run": report["model_run"]}, indent=2))


if __name__ == "__main__":
    main()