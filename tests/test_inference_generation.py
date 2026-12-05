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
