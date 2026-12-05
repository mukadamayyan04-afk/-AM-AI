import pytest
from novara.capabilities import list_capabilities, route_task

def test_registry_covers_ultra_domains():
    names = {item["name"] for item in list_capabilities()}
    assert {"chat","multilingual","coding","app_development","math_reasoning","research","image_understanding","image_generation","video_understanding","video_generation","audio_understanding"} <= names

@pytest.mark.parametrize("capability", ["image_understanding","image_generation","video_understanding","video_generation","audio_understanding"])
def test_media_routes_require_specialist_backend(capability):
    result = route_task("Describe this media", capability)
    assert result["backend_required"] is True
    assert result["ready_to_execute"] is False

def test_coding_alias_does_not_claim_ready():
    result = route_task("Write a Kotlin app screen", "programming")
    assert result["capability"] == "coding"
    assert result["route"] == "novara_core"
    assert result["ready_to_execute"] is False

def test_aliases_and_invalid_inputs():
    assert route_task("Solve 12*12", "math")["capability"] == "math_reasoning"
    with pytest.raises(ValueError):
        route_task("", "chat")
    with pytest.raises(ValueError):
        route_task("hello", "unknown-capability")
    with pytest.raises(ValueError):
        route_task("x" * 12001, "chat")
