"""Truthful capability registry for the NOVARA Ultra hybrid architecture."""
from __future__ import annotations

CAPABILITIES = {
    "chat": {"family":"language","execution":"novara_core","state":"foundation_only","requires":["approved multilingual corpus","trained base checkpoint","instruction tuning"]},
    "multilingual": {"family":"language","execution":"novara_core","state":"data_and_training_required","languages":["English","Hindi","Marathi","Roman Hinglish"],"requires":["balanced language data","script-aware evaluation","instruction tuning"]},
    "coding": {"family":"software","execution":"novara_core","state":"prompt_helper_foundation","languages":["Python","JavaScript","TypeScript","Java","Kotlin","Swift","Rust","Go","C","C++","SQL","HTML","CSS"],"requires":["licensed code corpus","code instruction data","unit-test evaluation"],"safety":"Generated code is untrusted; never execute it automatically."},
    "app_development": {"family":"software","execution":"novara_core","state":"prompt_helper_foundation","requires":["licensed code corpus","app-development instruction data","build/test evaluation"]},
    "math_reasoning": {"family":"reasoning","execution":"novara_core_plus_allowlisted_tools","state":"bounded_tool_foundation","requires":["reasoning instruction data","held-out math evaluation"]},
    "research": {"family":"knowledge","execution":"local_retrieval_or_external_connector","state":"local_retrieval_foundation","requires":["attributed knowledge sources","retrieval evaluation","fresh-source connector for current facts"]},
    "image_understanding": {"family":"vision","execution":"external_encoder_plus_trained_projector","state":"integration_required","requires":["licensed image-text pairs","pinned vision encoder","trained adapter","visual evaluation"]},
    "image_generation": {"family":"vision_generation","execution":"external_image_generator","state":"external_model_required","requires":["separately hosted or locally installed image model","model license review","generation safety checks"]},
    "video_understanding": {"family":"video","execution":"video_frame_encoder_plus_optional_audio_encoder","state":"integration_required","requires":["licensed video samples","frame sampling policy","audio/video alignment","temporal evaluation"]},
    "video_generation": {"family":"video_generation","execution":"external_video_generator","state":"external_model_required","requires":["separately hosted or locally installed video model","model license review","generation safety checks"]},
    "audio_understanding": {"family":"audio","execution":"external_audio_encoder_or_asr","state":"integration_required","requires":["licensed speech/audio data","pinned audio encoder","trained adapter","speech evaluation"]},
}

def get_capability(name: str) -> dict:
    if not isinstance(name, str) or name not in CAPABILITIES:
        raise ValueError("Unknown NOVARA capability")
    return {key: list(value) if isinstance(value, list) else value for key, value in CAPABILITIES[name].items()}

def list_capabilities() -> list[dict]:
    return [{"name": name, **get_capability(name)} for name in sorted(CAPABILITIES)]
