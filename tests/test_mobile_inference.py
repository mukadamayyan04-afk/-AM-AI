import pytest

from novara import NovaraConfig
from novara.inference.mobile import estimate_kv_cache_bytes, fit_context_to_memory


def test_kv_cache_memory_estimate_matches_architecture():
    config = NovaraConfig(vocab_size=64, max_seq_len=128, d_model=32, n_layers=2,
                          n_heads=4, mlp_hidden_dim=64)
    # 2 (K/V) * 2 layers * batch 1 * seq 128 * width 32 * 4 bytes
    assert estimate_kv_cache_bytes(config) == 2 * 2 * 128 * 32 * 4


def test_mobile_context_planner_respects_budget_and_model_limit():
    config = NovaraConfig(vocab_size=64, max_seq_len=128, d_model=32, n_layers=2,
                          n_heads=4, mlp_hidden_dim=64)
    one_token = estimate_kv_cache_bytes(config, sequence_length=1)
    result = fit_context_to_memory(config, one_token * 20, safety_fraction=1.0)
    assert result["recommended_context_tokens"] == 20
    assert result["estimated_kv_cache_bytes"] <= result["budget_bytes"]


@pytest.mark.parametrize("budget", [0, -1, True, 1.5])
def test_mobile_context_planner_rejects_invalid_budget(budget):
    config = NovaraConfig(vocab_size=64, max_seq_len=128, d_model=32, n_layers=2,
                          n_heads=4, mlp_hidden_dim=64)
    with pytest.raises(ValueError):
        fit_context_to_memory(config, budget)
