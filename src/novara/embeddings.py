import torch
from torch import nn
from .config import NovaraConfig

class TokenPositionEmbedding(nn.Module):
    """Token embeddings; position information is supplied by RoPE in attention."""
    def __init__(self, config: NovaraConfig) -> None:
        super().__init__()
        self.token = nn.Embedding(config.vocab_size, config.d_model)
        self.dropout = nn.Dropout(config.dropout)

    def forward(self, input_ids: torch.Tensor) -> torch.Tensor:
        return self.dropout(self.token(input_ids))