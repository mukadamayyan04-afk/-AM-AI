"""Validated decoding settings and sampling helpers shared by inference clients."""
from dataclasses import dataclass
import torch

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

def sample_next_token(logits, history_ids, config, generator=None):
    """Apply repetition penalty, top-k and nucleus filtering before sampling."""
    config.validate()
    scores = logits.clone()
    if config.repetition_penalty != 1.0 and history_ids.numel():
        seen = torch.unique(history_ids)
        prior = scores[:, seen]
        scores[:, seen] = torch.where(prior < 0, prior * config.repetition_penalty,
                                      prior / config.repetition_penalty)
    scores = scores / float(config.temperature)
    if config.top_k > 0:
        k = min(config.top_k, scores.size(-1))
        threshold = torch.topk(scores, k, dim=-1).values[:, -1, None]
        scores = scores.masked_fill(scores < threshold, -float("inf"))
    if config.top_p < 1.0:
        sorted_scores, sorted_indices = torch.sort(scores, descending=True, dim=-1)
        cumulative = torch.softmax(sorted_scores, dim=-1).cumsum(dim=-1)
        remove = cumulative > config.top_p
        remove[..., 1:] = remove[..., :-1].clone()
        remove[..., 0] = False
        sorted_scores = sorted_scores.masked_fill(remove, -float("inf"))
        filtered = torch.full_like(scores, -float("inf"))
        scores = filtered.scatter(1, sorted_indices, sorted_scores)
    probs = torch.softmax(scores, dim=-1)
    if not torch.isfinite(probs).all() or (probs.sum(dim=-1) <= 0).any():
        raise RuntimeError("Sampling distribution is invalid")
    return torch.multinomial(probs, num_samples=1, generator=generator)
