"""Validate manifest-only image/audio/text examples without copying media."""
import json
from pathlib import Path
ALLOWED_MODALITIES = {"text", "image", "audio", "video", "image_text", "audio_text",
                      "video_text", "audio_video_text", "audio_image_text"}

def validate_manifest(path):
    source=Path(path); root=source.parent.resolve(); checked=0; errors=[]
    with source.open(encoding="utf-8") as handle:
        for line_no,line in enumerate(handle,1):
            if not line.strip(): continue
            try:
                row=json.loads(line); modality=row.get("modality")
                if modality not in ALLOWED_MODALITIES: raise ValueError(f"unsupported modality {modality!r}")
                if not isinstance(row.get("text",""),str): raise ValueError("text must be a string")
                for key in ("image","audio","video"):
                    value=row.get(key)
                    if value is not None:
                        candidate=(root/value).resolve()
                        if root not in candidate.parents and candidate!=root: raise ValueError(f"{key} path escapes manifest directory")
                        if not candidate.is_file(): raise ValueError(f"{key} file does not exist: {value}")
                if modality in {"image","image_text","audio_image_text"} and not row.get("image"): raise ValueError("image path required")
                if modality in {"audio","audio_text","audio_image_text","audio_video_text"} and not row.get("audio"): raise ValueError("audio path required")
                if modality in {"video","video_text","audio_video_text"} and not row.get("video"): raise ValueError("video path required")
                checked+=1
            except Exception as exc: errors.append({"line":line_no,"error":str(exc)})
    return {"manifest":str(source),"records_checked":checked,"errors":errors,"valid":not errors}

def main():
    import argparse
    p=argparse.ArgumentParser(description=__doc__); p.add_argument("--manifest",required=True); a=p.parse_args()
    result=validate_manifest(a.manifest); print(json.dumps(result,indent=2))
    if not result["valid"]: raise SystemExit(1)
if __name__=="__main__": main()