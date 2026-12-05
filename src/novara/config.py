from dataclasses import asdict, dataclass
import json
from pathlib import Path
from typing import Any

@dataclass
class NovaraConfig:
    model_name: str = "AM NOVARA Base"
    vocab_size: int = 32000
    max_seq_len: int = 2048
    d_model: int = 512
    n_layers: int = 8
    n_heads: int = 8
    mlp_hidden_dim: int = 1376
    dropout: float = 0.0
    rope_theta: float = 10000.0
    tie_embeddings: bool = True
    bias: bool = False

    def __post_init__(self) -> None:
        if self.vocab_size <= 0 or self.max_seq_len <= 0:
            raise ValueError("vocab_size and max_seq_len must be positive")
        if self.d_model <= 0 or self.n_layers <= 0 or self.n_heads <= 0:
            raise ValueError("model dimensions must be positive")
        if self.d_model % self.n_heads:
            raise ValueError("d_model must be divisible by n_heads")
        if (self.d_model // self.n_heads) % 2:
            raise ValueError("head dimension must be even for RoPE")
        if self.mlp_hidden_dim <= 0:
            raise ValueError("mlp_hidden_dim must be positive")
        if not 0.0 <= self.dropout < 1.0:
            raise ValueError("dropout must be in [0, 1)")
        if self.rope_theta <= 0:
            raise ValueError("rope_theta must be positive")

    @classmethod
    def from_json(cls, path: str | Path) -> "NovaraConfig":
        with Path(path).open("r", encoding="utf-8") as f:
            data: dict[str, Any] = json.load(f)
        return cls(**data)

    def to_dict(self) -> dict[str, Any]:
        return asdict(self)