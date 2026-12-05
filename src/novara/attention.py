import math
import torch
from torch import nn
from torch.nn import functional as F
from .config import NovaraConfig


def _rotate_half(x: torch.Tensor) -> torch.Tensor:
    x1, x2 = x.chunk(2, dim=-1)
    return torch.cat((-x2, x1), dim=-1)


def apply_rope(q: torch.Tensor, k: torch.Tensor, theta: float,
               position_offset: int = 0) -> tuple[torch.Tensor, torch.Tensor]:
    """Apply RoPE using absolute positions, including incremental decode offsets."""
    head_dim = q.size(-1)
    seq_len = q.size(-2)
    inv_freq = 1.0 / (theta ** (torch.arange(0, head_dim, 2, device=q.device, dtype=torch.float32) / head_dim))
    positions = torch.arange(position_offset, position_offset + seq_len, device=q.device, dtype=torch.float32)
    freqs = torch.outer(positions, inv_freq)
    angles = torch.cat((freqs, freqs), dim=-1)[None, None, :, :]
    cos = angles.cos().to(dtype=q.dtype)
    sin = angles.sin().to(dtype=q.dtype)
    return q * cos + _rotate_half(q) * sin, k * cos + _rotate_half(k) * sin


class CausalSelfAttention(nn.Module):
    def __init__(self, config: NovaraConfig) -> None:
        super().__init__()
        self.n_heads = config.n_heads
        self.head_dim = config.d_model // config.n_heads
        self.rope_theta = config.rope_theta
        self.qkv = nn.Linear(config.d_model, 3 * config.d_model, bias=config.bias)
        self.out_proj = nn.Linear(config.d_model, config.d_model, bias=config.bias)
        self.attn_dropout = config.dropout
        self.resid_dropout = nn.Dropout(config.dropout)

    def forward(self, x: torch.Tensor, past_key_value=None, use_cache: bool = False):
        batch, seq_len, width = x.shape
        q, k, v = self.qkv(x).split(width, dim=-1)

        def heads(t: torch.Tensor) -> torch.Tensor:
            return t.view(batch, seq_len, self.n_heads, self.head_dim).transpose(1, 2)

        q, k, v = heads(q), heads(k), heads(v)
        past_len = 0
        if past_key_value is not None:
            past_k, past_v = past_key_value
            if past_k.shape[:2] != k.shape[:2] or past_k.shape[-1] != k.shape[-1]:
                raise ValueError("KV cache shape does not match current attention input")
            past_len = past_k.size(-2)
        q, k = apply_rope(q, k, self.rope_theta, position_offset=past_len)
        if past_key_value is not None:
            k = torch.cat((past_k, k), dim=-2)
            v = torch.cat((past_v, v), dim=-2)

        if past_len:
            q_positions = torch.arange(past_len, past_len + seq_len, device=x.device)
            k_positions = torch.arange(k.size(-2), device=x.device)
            causal_mask = k_positions.unsqueeze(0) <= q_positions.unsqueeze(1)
            y = F.scaled_dot_product_attention(
                q, k, v, attn_mask=causal_mask[None, None, :, :],
                dropout_p=self.attn_dropout if self.training else 0.0,
                is_causal=False,
            )
        else:
            y = F.scaled_dot_product_attention(
                q, k, v, attn_mask=None,
                dropout_p=self.attn_dropout if self.training else 0.0,
                is_causal=True,
            )
        y = y.transpose(1, 2).contiguous().view(batch, seq_len, width)
        y = self.resid_dropout(self.out_proj(y))
        if use_cache:
            return y, (k, v)
        return y
