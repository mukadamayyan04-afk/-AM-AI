"""Deterministic routing metadata; this module never calls external models."""
from __future__ import annotations
from .registry import CAPABILITIES, get_capability

MAX_TASK_CHARS = 12000
_ALIASES = {
    "chat":"chat","conversation":"chat","general":"chat",
    "multilingual":"multilingual","translation":"multilingual",
    "coding":"coding","code":"coding","programming":"coding",
    "app":"app_development","website":"app_development",
    "app_development":"app_development","web_development":"app_development",
    "math":"math_reasoning","reasoning":"math_reasoning","math_reasoning":"math_reasoning",
    "research":"research","search":"research",
    "image_understanding":"image_understanding","vision":"image_understanding",
    "image_generation":"image_generation","generate_image":"image_generation",
    "video_understanding":"video_understanding","video_analysis":"video_understanding",
    "video_generation":"video_generation","generate_video":"video_generation",
    "audio":"audio_understanding","audio_understanding":"audio_understanding",
}

def route_task(task: str, requested_capability: str) -> dict:
    if not isinstance(task, str) or not task.strip() or len(task) > MAX_TASK_CHARS:
        raise ValueError("task must be a non-empty string of at most 12000 characters")
    if not isinstance(requested_capability, str):
        raise ValueError("requested_capability must be a string")
    capability = _ALIASES.get(requested_capability.strip().lower())
    if capability not in CAPABILITIES:
        raise ValueError("Unsupported capability request")
    descriptor = get_capability(capability)
    external = descriptor["state"] in {"integration_required", "external_model_required"}
    return {
        "capability": capability,
        "route": descriptor["execution"],
        "state": descriptor["state"],
        "ready_to_execute": False,
        "backend_required": external,
        "task": task.strip(),
        "requirements": descriptor.get("requires", []),
        "notice": ("A compatible specialist backend must be configured and verified before execution."
                   if external else
                   "Routing metadata only; trained-checkpoint and runtime readiness must be checked separately."),
    }
