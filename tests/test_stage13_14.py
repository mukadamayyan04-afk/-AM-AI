import pytest
import torch
from novara.config import NovaraConfig
from novara.training.preflight import inspect_training_environment
from novara.training.benchmark import benchmark

def test_42m_config_is_valid_and_near_target():
    cfg = NovaraConfig.from_json("configs/novara-base-42m.json")
    report = inspect_training_environment(cfg)
    assert 35_000_000 < report["parameter_count"] < 50_000_000
    assert cfg.vocab_size == 32000 and cfg.max_seq_len == 2048

def test_preflight_reports_hardware_truthfully():
    report = inspect_training_environment(NovaraConfig(vocab_size=128, max_seq_len=16,
        d_model=32, n_layers=1, n_heads=4, mlp_hidden_dim=64))
    assert report["runtime"]["cuda_available"] == torch.cuda.is_available()
    assert report["ready_for_gpu_training"] == torch.cuda.is_available()

def test_synthetic_benchmark_cpu_smoke():
    cfg = NovaraConfig(vocab_size=64, max_seq_len=8, d_model=16,
        n_layers=1, n_heads=2, mlp_hidden_dim=32)
    result = benchmark(cfg, batch_size=1, steps=1, device_name="cpu", amp="none")
    assert result["data_kind"] == "synthetic_random_tokens"
    assert result["training_status"] == "benchmark_only_no_corpus_pretraining"
    assert result["tokens_per_second"] > 0

def test_explicit_cuda_benchmark_refuses_missing_gpu():
    if not torch.cuda.is_available():
        cfg = NovaraConfig(vocab_size=64, max_seq_len=8, d_model=16,
            n_layers=1, n_heads=2, mlp_hidden_dim=32)
        with pytest.raises(RuntimeError, match="CUDA"):
            benchmark(cfg, batch_size=1, steps=1, device_name="cuda")