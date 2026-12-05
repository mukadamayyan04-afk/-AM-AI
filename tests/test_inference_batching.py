import pytest
import torch

from novara import NovaraConfig, NovaraModel
from novara.inference.runtime import NovaraRuntime


class TinyTokenizer:
    bos_token_id = 1
    eos_token_id = 2
    vocab_size = 32

    def encode(self, text):
        return [3 + (ord(ch) % 29) for ch in text]

    def decode(self, ids):
        return "|".join(str(int(token)) for token in ids)


def test_batched_incremental_kv_cache_matches_individual_logits():
    torch.manual_seed(23)
    config = NovaraConfig(vocab_size=32, max_seq_len=16, d_model=32, n_layers=2,
                          n_heads=4, mlp_hidden_dim=64, dropout=0.0)
    model = NovaraModel(config).eval()
    tokens = torch.tensor([[3, 4, 5, 6], [7, 8, 9, 10]])
    with torch.inference_mode():
        full = model(tokens).logits[:, -1, :]
        prefix = model(tokens[:, :-1], use_cache=True)
        step = model(tokens[:, -1:], past_key_values=prefix.past_key_values,
                     use_cache=True).logits[:, -1, :]
    assert torch.allclose(full, step, atol=2e-5, rtol=2e-5)


def test_runtime_static_batch_generation_and_length_guard():
    torch.manual_seed(31)
    config = NovaraConfig(vocab_size=32, max_seq_len=16, d_model=32, n_layers=2,
                          n_heads=4, mlp_hidden_dim=64, dropout=0.0)
    runtime = NovaraRuntime.__new__(NovaraRuntime)
    runtime.config = config
    runtime.tokenizer = TinyTokenizer()
    runtime.device = torch.device("cpu")
    runtime.model = NovaraModel(config).eval()
    results = runtime.generate_batch(["abc", "xyz"], max_new_tokens=3, seed=4)
    assert len(results) == 2
    assert all(isinstance(item, str) for item in results)
    with pytest.raises(ValueError, match="equal tokenized lengths"):
        runtime.generate_batch(["a", "longer"], max_new_tokens=2)


def test_runtime_batch_rejects_more_than_eight_prompts():
    runtime = NovaraRuntime.__new__(NovaraRuntime)
    with pytest.raises(ValueError, match="1 to 8"):
        runtime.generate_batch(["x"] * 9)
