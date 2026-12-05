# Stage 8 — Vision and audio expansion

NOVARA now has pluggable feature adapters for externally encoded image and audio features. The bridge maps feature sequences into the decoder hidden width and combines them with text embeddings. The model accepts input embeddings for this path.

Important boundary: these adapters are randomly initialized trainable projectors, not image/audio encoders. They do not decode raw JPEG, PNG, WAV, or MP3; they do not transcribe speech; and they do not provide visual/audio understanding until paired encoders and adapters are trained on appropriately licensed aligned data. No pretrained encoder weights are bundled or silently downloaded.

Feature contract: [batch, feature_tokens, feature_dimension]. Example:

    import torch
    from novara.model import NovaraModel
    from novara.multimodal import MultimodalBridge, prepare_multimodal_inputs

    bridge = MultimodalBridge(d_model=512, vision_dim=768, audio_dim=1024)
    # image_features/audio_features come from an independently selected encoder
    embeds = prepare_multimodal_inputs(model, input_ids, bridge,
        vision_features=image_features, audio_features=audio_features)
    output = model(inputs_embeds=embeds)

The optional JSONL manifest validator checks modality declarations and safe local media paths:

    python -m novara.multimodal.data --manifest data/multimodal/manifest.jsonl

See docs/MULTIMODAL_DATA.md for data contract and provenance requirements.