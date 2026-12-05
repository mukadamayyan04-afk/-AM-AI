"""Independent NOVARA multimodal feature bridges (encoders are pluggable)."""
from .adapters import ModalityProjector, MultimodalBridge, prepare_multimodal_inputs, save_bridge, load_bridge
from .data import validate_manifest
__all__ = ["ModalityProjector", "MultimodalBridge", "prepare_multimodal_inputs", "save_bridge", "load_bridge", "validate_manifest"]