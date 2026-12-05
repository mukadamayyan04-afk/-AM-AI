"""Colab smoke check for the NOVARA Ultra capability scaffolding.

Run from the repository root:
    python scripts/colab_ultra_preflight.py
This does not download datasets, approve rights, or start training.
"""
from __future__ import annotations
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

from novara.capabilities import list_capabilities, route_task  # noqa: E402


def main() -> int:
    manifest_path = ROOT / "configs" / "novara-ultra-capabilities.json"
    manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
    if manifest.get("architecture") != "hybrid_core_plus_specialists":
        raise SystemExit("FAIL: unexpected capability architecture")

    capabilities = list_capabilities()
    smoke = {
        "coding": route_task("Create a small Python function", "coding"),
        "image_generation": route_task("Create a landscape image", "image_generation"),
        "video_generation": route_task("Create a short animation", "video_generation"),
    }
    assert smoke["coding"]["ready_to_execute"] is False
    assert smoke["image_generation"]["backend_required"] is True
    assert smoke["video_generation"]["backend_required"] is True

    print("NOVARA ULTRA PREFLIGHT: PASS")
    print("Architecture:", manifest["architecture"])
    print("Registered capabilities:", len(capabilities))
    for item in capabilities:
        print(f'- {item["name"]}: {item["state"]}')
    print("Sample QA files:")
    sample_dir = ROOT / "data" / "candidate_samples" / "sangraha_verified"
    for lang in ("hin", "mar", "eng"):
        path = sample_dir / f"{lang}.raw.jsonl"
        if not path.exists():
            print(f"- {lang}: not present (sample import not run in this runtime)")
            continue
        seen = nonempty = empty = 0
        with path.open(encoding="utf-8") as handle:
            for line in handle:
                row = json.loads(line)
                raw = row.get("raw_row") or {}
                text = raw.get("text")
                seen += 1
                if isinstance(text, str) and text.strip():
                    nonempty += 1
                else:
                    empty += 1
        print(f"- {lang}: rows={seen}, nonempty_text={nonempty}, empty_text={empty}")
    print("TRAINING: NOT STARTED. Rights approvals and human duplicate review remain mandatory.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
