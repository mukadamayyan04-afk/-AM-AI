import pytest
from novara.inference.generation import GenerationConfig

def test_generation_defaults_validate():
    config = GenerationConfig().validate()
    assert config.to_dict()["max_new_tokens"] == 128

@pytest.mark.parametrize("kwargs", [
    {"max_new_tokens": 0}, {"max_new_tokens": True}, {"temperature": 0},
    {"temperature": 3}, {"top_k": -1}, {"top_p": 0}, {"top_p": 1.1},
    {"repetition_penalty": 0.1}, {"seed": -1}, {"seed": True},
])
def test_invalid_generation_settings_rejected(kwargs):
    with pytest.raises(ValueError):
        GenerationConfig(**kwargs).validate()


def test_seeded_sampling_is_reproducible():
    import torch
    from novara.inference.generation import sample_next_token
    cfg = GenerationConfig(seed=123, top_k=0).validate()
    logits = torch.tensor([[1.0, 2.0, 3.0, 4.0]])
    a = sample_next_token(logits, torch.tensor([[0, 1]]), cfg,
                          torch.Generator().manual_seed(123))
    b = sample_next_token(logits, torch.tensor([[0, 1]]), cfg,
                          torch.Generator().manual_seed(123))
    assert torch.equal(a, b)

def test_nucleus_filter_keeps_highest_probability_token():
    import torch
    from novara.inference.generation import sample_next_token
    cfg = GenerationConfig(top_k=0, top_p=0.5, temperature=1.0).validate()
    logits = torch.tensor([[8.0, 1.0, 0.0, -1.0]])
    for _ in range(5):
        token = sample_next_token(logits, torch.tensor([[0]]), cfg)
        assert token.item() == 0

def test_generation_config_repetition_bounds():
    with pytest.raises(ValueError):
        GenerationConfig(repetition_penalty=2.1).validate()
