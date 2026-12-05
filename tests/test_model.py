import torch
from novara import NovaraConfig, NovaraModel

def tiny_config():
    return NovaraConfig(vocab_size=128, max_seq_len=32, d_model=32, n_layers=2,
                        n_heads=4, mlp_hidden_dim=64, dropout=0.0)

def test_forward_shapes_and_loss():
    model = NovaraModel(tiny_config())
    tokens = torch.randint(0, 128, (2, 12))
    out = model(tokens, targets=tokens)
    assert out.logits.shape == (2, 12, 128)
    assert out.loss is not None and torch.isfinite(out.loss)

def test_backward_has_gradients():
    model = NovaraModel(tiny_config())
    tokens = torch.randint(0, 128, (2, 10))
    out = model(tokens, targets=tokens)
    out.loss.backward()
    assert any(p.grad is not None for p in model.parameters())

def test_tied_embeddings_and_parameter_count():
    model = NovaraModel(tiny_config())
    assert model.lm_head.weight.data_ptr() == model.embeddings.token.weight.data_ptr()
    assert model.parameter_count() == sum(p.numel() for p in model.parameters())

def test_rejects_too_long_sequence():
    model = NovaraModel(tiny_config())
    tokens = torch.zeros((1, 33), dtype=torch.long)
    try:
        model(tokens)
    except ValueError as exc:
        assert "max_seq_len" in str(exc)
    else:
        raise AssertionError("Expected sequence length validation")