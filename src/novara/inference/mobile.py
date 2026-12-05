"""Memory budgeting helpers for constrained/mobile inference deployments."""
from __future__ import annotations


def estimate_kv_cache_bytes(config, *, batch_size=1, sequence_length=None, dtype_bytes=4):
    """Estimate key+value cache storage; excludes model weights and allocator overhead."""
    sequence_length = config.max_seq_len if sequence_length is None else sequence_length
    for name, value in (("batch_size", batch_size), ("sequence_length", sequence_length),
                        ("dtype_bytes", dtype_bytes)):
        if isinstance(value, bool) or not isinstance(value, int) or value < 1:
            raise ValueError(f"{name} must be a positive integer")
    head_dim = config.d_model // config.n_heads
    return 2 * config.n_layers * batch_size * sequence_length * config.n_heads * head_dim * dtype_bytes


def fit_context_to_memory(config, memory_budget_bytes, *, batch_size=1,
                          dtype_bytes=4, safety_fraction=0.5):
    """Return a conservative context limit using only the KV-cache budget.

    memory_budget_bytes is the caller's explicit cache budget, not detected free RAM.
    The returned limit never exceeds the model's configured maximum sequence length.
    """
    if isinstance(memory_budget_bytes, bool) or not isinstance(memory_budget_bytes, int) or memory_budget_bytes < 1:
        raise ValueError("memory_budget_bytes must be a positive integer")
    if isinstance(safety_fraction, bool) or not isinstance(safety_fraction, (int, float)) or not 0 < safety_fraction <= 1:
        raise ValueError("safety_fraction must be in (0, 1]")
    bytes_per_token = estimate_kv_cache_bytes(
        config, batch_size=batch_size, sequence_length=1, dtype_bytes=dtype_bytes)
    budget = int(memory_budget_bytes * safety_fraction)
    tokens = min(config.max_seq_len, budget // bytes_per_token)
    return {
        "recommended_context_tokens": max(0, tokens),
        "estimated_kv_cache_bytes": estimate_kv_cache_bytes(
            config, batch_size=batch_size, sequence_length=max(1, tokens),
            dtype_bytes=dtype_bytes) if tokens else 0,
        "budget_bytes": memory_budget_bytes,
        "safety_fraction": float(safety_fraction),
        "limitations": "KV-cache estimate only; excludes model weights, activations, runtime overhead and Android OS memory."
    }
