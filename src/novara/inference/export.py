"""Export a portable NOVARA checkpoint/tokenizer bundle with hashes."""
import argparse,hashlib,json,shutil
from pathlib import Path
import torch

def digest(path):
    h=hashlib.sha256()
    with Path(path).open("rb") as f:
        for chunk in iter(lambda:f.read(1024*1024),b""): h.update(chunk)
    return h.hexdigest()

def export_bundle(checkpoint,tokenizer,output,name="AM NOVARA",version="0.1.0"):
    checkpoint=Path(checkpoint); tokenizer=Path(tokenizer); out=Path(output)
    if not checkpoint.is_file() or not tokenizer.is_file(): raise FileNotFoundError("Checkpoint and tokenizer required")
    out.mkdir(parents=True,exist_ok=True); ckpt_out=out/"model.pt"; tok_out=out/"tokenizer.json"
    shutil.copy2(checkpoint,ckpt_out); shutil.copy2(tokenizer,tok_out)
    state=torch.load(ckpt_out,map_location="cpu",weights_only=False)
    manifest={"format":"novara-native-v1","name":name,"version":version,"config":state["config"],"checkpoint":"model.pt","tokenizer":"tokenizer.json","sha256":{"model.pt":digest(ckpt_out),"tokenizer.json":digest(tok_out)}}
    (out/"manifest.json").write_text(json.dumps(manifest,indent=2),encoding="utf-8"); return manifest

def main():
    p=argparse.ArgumentParser(description=__doc__); p.add_argument("--checkpoint",required=True); p.add_argument("--tokenizer",required=True); p.add_argument("--output",required=True); p.add_argument("--name",default="AM NOVARA"); p.add_argument("--version",default="0.1.0")
    a=p.parse_args(); print(json.dumps(export_bundle(a.checkpoint,a.tokenizer,a.output,a.name,a.version),indent=2))
if __name__=="__main__": main()