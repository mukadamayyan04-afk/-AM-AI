"""Validated decoding settings shared by CLI, API and Android clients."""
from dataclasses import dataclass

@dataclass(frozen=True)
class GenerationConfig:
    max_new_tokens: int = 128
    temperature: float = 0.8
    top_k: int = 40
    top_p: float = 1.0
    repetition_penalty: float = 1.0
    seed: int | None = None

    def validate(self):
        if isinstance(self.max_new_tokens, bool) or not isinstance(self.max_new_tokens, int) or not 1 <= self.max_new_tokens <= 4096:
            raise ValueError("max_new_tokens must be an integer from 1 to 4096")
        if isinstance(self.temperature, bool) or not isinstance(self.temperature, (int, float)) or not 0 < self.temperature <= 2:
            raise ValueError("temperature must be in (0, 2]")
        if isinstance(self.top_k, bool) or not isinstance(self.top_k, int) or not 0 <= self.top_k <= 5000:
            raise ValueError("top_k must be an integer from 0 to 5000")
        if isinstance(self.top_p, bool) or not isinstance(self.top_p, (int, float)) or not 0 < self.top_p <= 1:
            raise ValueError("top_p must be in (0, 1]")
        if isinstance(self.repetition_penalty, bool) or not isinstance(self.repetition_penalty, (int, float)) or not 0.5 <= self.repetition_penalty <= 2:
            raise ValueError("repetition_penalty must be in [0.5, 2]")
        if self.seed is not None and (isinstance(self.seed, bool) or not isinstance(self.seed, int) or self.seed < 0):
            raise ValueError("seed must be a non-negative integer or None")
        return self

    def to_dict(self):
        self.validate()
        return {"max_new_tokens": self.max_new_tokens, "temperature": float(self.temperature),
                "top_k": self.top_k, "top_p": float(self.top_p),
                "repetition_penalty": float(self.repetition_penalty), "seed": self.seed}
