import torch
from novara import NovaraConfig, NovaraModel
from novara.attention import apply_rope

def test_rope_preserves_shape_and_finiteness():
    q = torch.randn(2, 4, 7, 8)
    k = torch.randn(2, 4, 7, 8)
    qr, kr = apply_rope(q, k, 10000.0)
    assert qr.shape == q.shape and kr.shape == k.shape
    assert torch.isfinite(qr).all() and torch.isfinite(kr).all()

def test_attention_is_causal():
    torch.manual_seed(7)
    config = NovaraConfig(vocab_size=64, max_seq_len=16, d_model=32, n_layers=2,
                          n_heads=4, mlp_hidden_dim=64, dropout=0.0)
    model = NovaraModel(config).eval()
    first = torch.tensor([[1, 2, 3, 4, 5, 6]])
    changed_future = torch.tensor([[1, 2, 3, 40, 41, 42]])
    with torch.no_grad():
        logits_a = model(first).logits
        logits_b = model(changed_future).logits
    assert torch.allclose(logits_a[:, :3], logits_b[:, :3], atol=1e-6, rtol=1e-5)

def test_incremental_kv_cache_matches_full_sequence_logits():
    torch.manual_seed(19)
    config = NovaraConfig(vocab_size=64, max_seq_len=16, d_model=32, n_layers=2,
                          n_heads=4, mlp_hidden_dim=64, dropout=0.0)
    model = NovaraModel(config).eval()
    tokens = torch.tensor([[1, 2, 3, 4, 5]])
    with torch.inference_mode():
        full = model(tokens).logits[:, -1, :]
        prefix = model(tokens[:, :-1], use_cache=True)
        incremental = model(tokens[:, -1:], past_key_values=prefix.past_key_values,
                            use_cache=True).logits[:, -1, :]
    assert torch.allclose(full, incremental, atol=2e-5, rtol=2e-5)


def test_kv_cache_rejects_context_overflow():
    config = NovaraConfig(vocab_size=64, max_seq_len=4, d_model=32, n_layers=2,
                          n_heads=4, mlp_hidden_dim=64, dropout=0.0)
    model = NovaraModel(config).eval()
    with torch.inference_mode():
        prefix = model(torch.tensor([[1, 2, 3]]), use_cache=True)
        try:
            model(torch.tensor([[4, 5]]), past_key_values=prefix.past_key_values,
                  use_cache=True)
        except ValueError as exc:
            assert "max_seq_len" in str(exc)
        else:
            raise AssertionError("Expected cached context overflow validation")
