"""Project externally encoded image/audio features into NOVARA's text embedding space."""
import torch
from torch import nn

class ModalityProjector(nn.Module):
    def __init__(self, input_dim: int, hidden_dim: int, output_dim: int, dropout: float = 0.0):
        super().__init__()
        if min(input_dim, hidden_dim, output_dim) <= 0:
            raise ValueError("Feature dimensions must be positive")
        self.norm = nn.LayerNorm(input_dim)
        self.proj = nn.Sequential(nn.Linear(input_dim, hidden_dim), nn.GELU(),
                                  nn.Linear(hidden_dim, output_dim), nn.Dropout(dropout))
    def forward(self, features: torch.Tensor) -> torch.Tensor:
        if features.ndim != 3:
            raise ValueError("Features must have shape [batch, tokens, feature_dim]")
        return self.proj(self.norm(features))

class MultimodalBridge(nn.Module):
    """Separate feature projectors with learned modality identity embeddings."""
    def __init__(self, d_model: int, vision_dim: int, audio_dim: int,
                 adapter_hidden_dim: int | None = None, dropout: float = 0.0,
                 video_dim: int | None = None, max_video_frames: int = 256):
        super().__init__()
        if max_video_frames < 1:
            raise ValueError("max_video_frames must be positive")
        hidden = adapter_hidden_dim or d_model * 2
        self.vision = ModalityProjector(vision_dim, hidden, d_model, dropout)
        self.audio = ModalityProjector(audio_dim, hidden, d_model, dropout)
        self.video = ModalityProjector(video_dim, hidden, d_model, dropout) if video_dim else None
        self.max_video_frames = max_video_frames
        self.video_time = nn.Embedding(max_video_frames, d_model) if video_dim else None
        self.vision_type = nn.Parameter(torch.zeros(1, 1, d_model))
        self.audio_type = nn.Parameter(torch.zeros(1, 1, d_model))
        self.video_type = nn.Parameter(torch.zeros(1, 1, d_model)) if video_dim else None
        nn.init.normal_(self.vision_type, std=0.02); nn.init.normal_(self.audio_type, std=0.02)
        if self.video_type is not None:
            nn.init.normal_(self.video_type, std=0.02)
    def forward(self, vision_features=None, audio_features=None, video_features=None):
        pieces = []
        if vision_features is not None: pieces.append(self.vision(vision_features) + self.vision_type)
        if audio_features is not None: pieces.append(self.audio(audio_features) + self.audio_type)
        if video_features is not None:
            if self.video is None:
                raise ValueError("This bridge was created without a video feature dimension")
            if video_features.ndim != 3:
                raise ValueError("Video features must have shape [batch, frames, feature_dim]")
            if video_features.size(1) > self.max_video_frames:
                raise ValueError(f"Video has more than max_video_frames={self.max_video_frames}")
            positions = torch.arange(video_features.size(1), device=video_features.device)
            time_embed = self.video_time(positions).unsqueeze(0)
            pieces.append(self.video(video_features) + self.video_type + time_embed)
        if not pieces: raise ValueError("At least one modality feature tensor is required")
        batch = pieces[0].size(0)
        if any(x.size(0) != batch for x in pieces): raise ValueError("Modality batch sizes must match")
        return torch.cat(pieces, dim=1)

def prepare_multimodal_inputs(model, input_ids, bridge: MultimodalBridge,
                              vision_features=None, audio_features=None, video_features=None):
    """Build [media feature tokens, text tokens] embeddings for NovaraModel."""
    if input_ids is None or input_ids.ndim != 2: raise ValueError("input_ids must be [batch, sequence]")
    text = model.embeddings(input_ids)
    media = bridge(vision_features=vision_features, audio_features=audio_features,
                   video_features=video_features)
    if media.size(0) != text.size(0): raise ValueError("Media and text batch sizes must match")
    combined = torch.cat((media.to(device=text.device, dtype=text.dtype), text), dim=1)
    if combined.size(1) > model.config.max_seq_len:
        raise ValueError(f"Combined sequence length {combined.size(1)} exceeds max_seq_len={model.config.max_seq_len}")
    return combined


def save_bridge(path, bridge: MultimodalBridge, metadata=None):
    """Atomically save adapter-only weights, independent of base-model weights."""
    import os
    from pathlib import Path
    target = Path(path)
    target.parent.mkdir(parents=True, exist_ok=True)
    temp = target.with_suffix(target.suffix + ".tmp")
    torch.save({"format_version": 1, "state_dict": bridge.state_dict(),
                "metadata": metadata or {}}, temp)
    os.replace(temp, target)


def load_bridge(path, bridge: MultimodalBridge, map_location="cpu"):
    payload = torch.load(path, map_location=map_location, weights_only=False)
    if payload.get("format_version") != 1:
        raise ValueError("Unsupported NOVARA multimodal adapter checkpoint")
    bridge.load_state_dict(payload["state_dict"])
    return payload.get("metadata", {})