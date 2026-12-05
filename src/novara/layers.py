import torch
from torch import nn
from .attention import CausalSelfAttention
from .config import NovaraConfig


class RMSNorm(nn.Module):
    def __init__(self, dim: int, eps: float = 1e-6) -> None:
        super().__init__()
        self.weight = nn.Parameter(torch.ones(dim))
        self.eps = eps

    def forward(self, x: torch.Tensor) -> torch.Tensor:
        norm = x.float().pow(2).mean(dim=-1, keepdim=True)
        x = x * torch.rsqrt(norm + self.eps).to(dtype=x.dtype)
        return x * self.weight


class SwiGLU(nn.Module):
    def __init__(self, config: NovaraConfig) -> None:
        super().__init__()
        self.gate_proj = nn.Linear(config.d_model, config.mlp_hidden_dim, bias=config.bias)
        self.up_proj = nn.Linear(config.d_model, config.mlp_hidden_dim, bias=config.bias)
        self.down_proj = nn.Linear(config.mlp_hidden_dim, config.d_model, bias=config.bias)
        self.dropout = nn.Dropout(config.dropout)

    def forward(self, x: torch.Tensor) -> torch.Tensor:
        return self.dropout(self.down_proj(torch.nn.functional.silu(self.gate_proj(x)) * self.up_proj(x)))


class TransformerBlock(nn.Module):
    def __init__(self, config: NovaraConfig) -> None:
        super().__init__()
        self.attn_norm = RMSNorm(config.d_model)
        self.attn = CausalSelfAttention(config)
        self.mlp_norm = RMSNorm(config.d_model)
        self.mlp = SwiGLU(config)

    def forward(self, x: torch.Tensor, past_key_value=None, use_cache: bool = False):
        if use_cache:
            attn_out, present = self.attn(self.attn_norm(x), past_key_value=past_key_value, use_cache=True)
            x = x + attn_out
            x = x + self.mlp(self.mlp_norm(x))
            return x, present
        x = x + self.attn(self.attn_norm(x))
        x = x + self.mlp(self.mlp_norm(x))
        return x
