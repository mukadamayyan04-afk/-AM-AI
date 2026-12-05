"""Local JSON model registry with immutable version entries."""
import hashlib,json
from pathlib import Path

def sha256(path):
    digest=hashlib.sha256()
    with Path(path).open("rb") as f:
        for chunk in iter(lambda:f.read(1024*1024),b""): digest.update(chunk)
    return digest.hexdigest()

class ModelRegistry:
    def __init__(self,path="models/registry.json"):
        self.path=Path(path); self.path.parent.mkdir(parents=True,exist_ok=True)
        if not self.path.exists(): self._write({"active":None,"models":[]})
    def _read(self): return json.loads(self.path.read_text(encoding="utf-8"))
    def _write(self,data):
        tmp=self.path.with_suffix(".tmp"); tmp.write_text(json.dumps(data,indent=2),encoding="utf-8"); tmp.replace(self.path)
    def register(self,name,version,checkpoint,tokenizer,activate=False):
        checkpoint=Path(checkpoint); tokenizer=Path(tokenizer)
        if not checkpoint.is_file() or not tokenizer.is_file(): raise FileNotFoundError("Checkpoint and tokenizer required")
        data=self._read(); key=f"{name}:{version}"
        if any(x["id"]==key for x in data["models"]): raise ValueError(f"Version already registered: {key}")
        item={"id":key,"name":name,"version":version,"checkpoint":str(checkpoint.resolve()),"tokenizer":str(tokenizer.resolve()),"checkpoint_sha256":sha256(checkpoint),"tokenizer_sha256":sha256(tokenizer)}
        data["models"].append(item)
        if activate or data["active"] is None: data["active"]=key
        self._write(data); return item
    def list(self): return self._read()
    def activate(self,model_id):
        data=self._read()
        if not any(x["id"]==model_id for x in data["models"]): raise KeyError(model_id)
        data["active"]=model_id; self._write(data); return model_id