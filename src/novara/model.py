from dataclasses import dataclass
import torch
from torch import nn
from torch.nn import functional as F
from .config import NovaraConfig
from .embeddings import TokenPositionEmbedding
from .layers import RMSNorm, TransformerBlock

@dataclass
class NovaraOutput:
    logits: torch.Tensor
    loss: torch.Tensor | None = None

class NovaraModel(nn.Module):
    """Decoder-only causal language model with independently initialized weights."""
    def __init__(self, config: NovaraConfig) -> None:
        super().__init__()
        self.config = config
        self.embeddings = TokenPositionEmbedding(config)
        self.blocks = nn.ModuleList([TransformerBlock(config) for _ in range(config.n_layers)])
        self.final_norm = RMSNorm(config.d_model)
        self.lm_head = nn.Linear(config.d_model, config.vocab_size, bias=False)
        if config.tie_embeddings:
            self.lm_head.weight = self.embeddings.token.weight
        self.apply(self._init_weights)
        # Keep tied weights tied after recursive initialization.
        if config.tie_embeddings:
            self.lm_head.weight = self.embeddings.token.weight

    @staticmethod
    def _init_weights(module: nn.Module) -> None:
        if isinstance(module, nn.Linear):
            nn.init.normal_(module.weight, mean=0.0, std=0.02)
            if module.bias is not None:
                nn.init.zeros_(module.bias)
        elif isinstance(module, nn.Embedding):
            nn.init.normal_(module.weight, mean=0.0, std=0.02)

    def parameter_count(self, trainable_only: bool = False) -> int:
        params = self.parameters()
        return sum(p.numel() for p in params if (p.requires_grad or not trainable_only))

    def forward(self, input_ids: torch.Tensor | None = None, targets: torch.Tensor | None = None, inputs_embeds: torch.Tensor | None = None) -> NovaraOutput:
        if (input_ids is None) == (inputs_embeds is None): raise ValueError("Provide exactly one input source")
        if inputs_embeds is not None:
            if inputs_embeds.ndim != 3 or inputs_embeds.size(-1) != self.config.d_model: raise ValueError("Invalid inputs_embeds shape")
            if inputs_embeds.size(1) > self.config.max_seq_len: raise ValueError(f"sequence length exceeds max_seq_len={self.config.max_seq_len}")
            x = inputs_embeds; input_shape = x.shape[:2]
        else:
            if input_ids.ndim != 2: raise ValueError("input_ids must be rank 2")
            if input_ids.size(1) > self.config.max_seq_len: raise ValueError(f"sequence length exceeds max_seq_len={self.config.max_seq_len}")
            if input_ids.numel() and (input_ids.min() < 0 or input_ids.max() >= self.config.vocab_size): raise ValueError("Token ID outside vocabulary")
            x = self.embeddings(input_ids); input_shape = input_ids.shape
        for block in self.blocks: x = block(x)
        logits = self.lm_head(self.final_norm(x)); loss = None
        if targets is not None:
            if targets.shape != input_shape: raise ValueError("Targets shape mismatch")
            loss = F.cross_entropy(logits.reshape(-1, logits.size(-1)), targets.reshape(-1), ignore_index=-100)
        return NovaraOutput(logits=logits, loss=loss)