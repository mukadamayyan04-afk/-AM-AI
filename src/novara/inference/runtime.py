"""Minimal native PyTorch inference runtime with incremental token generation."""
import torch
from ..config import NovaraConfig
from ..model import NovaraModel
from ..tokenizer import NovaraTokenizer
from ..training.checkpoint import load_checkpoint

class NovaraRuntime:
    def __init__(self, checkpoint, tokenizer_path, device="auto", quantize=False):
        if device=="auto": device="cuda" if torch.cuda.is_available() else "cpu"
        if device.startswith("cuda") and not torch.cuda.is_available(): raise RuntimeError("CUDA requested but unavailable")
        self.device=torch.device(device); payload=torch.load(checkpoint,map_location="cpu",weights_only=False)
        self.config=NovaraConfig(**payload["config"]); self.tokenizer=NovaraTokenizer(tokenizer_path)
        if self.tokenizer.vocab_size!=self.config.vocab_size: raise ValueError("Tokenizer vocabulary mismatch")
        self.model=NovaraModel(self.config); load_checkpoint(checkpoint,self.model,map_location="cpu",restore_random=False)
        self.quantized=False
        if quantize:
            if self.device.type!="cpu": raise ValueError("Dynamic INT8 quantization is CPU-only")
            self.model=torch.ao.quantization.quantize_dynamic(self.model,{torch.nn.Linear},dtype=torch.qint8); self.quantized=True
        self.model.to(self.device).eval()
    def prompt_ids(self,prompt):
        ids=self.tokenizer.encode(prompt); return ids or [self.tokenizer.bos_token_id]
    @torch.inference_mode()
    def generate_ids(self,prompt,max_new_tokens=128,temperature=0.8,top_k=40,stop_on_eos=True):
        if max_new_tokens<1 or temperature<=0: raise ValueError("Generation settings must be positive")
        ids=torch.tensor([self.prompt_ids(prompt)],dtype=torch.long,device=self.device)
        for _ in range(max_new_tokens):
            logits=self.model(ids[:,-self.config.max_seq_len:]).logits[:,-1,:]/temperature
            if top_k and top_k>0:
                values,_=torch.topk(logits,min(top_k,logits.size(-1))); logits=logits.masked_fill(logits<values[:,-1:],-float("inf"))
            nxt=torch.multinomial(torch.softmax(logits,dim=-1),1); token_id=int(nxt.item()); ids=torch.cat((ids,nxt),dim=1)
            if stop_on_eos and token_id==self.tokenizer.eos_token_id: break
        return ids[0].tolist()
    def generate(self,prompt,**kwargs): return self.tokenizer.decode(self.generate_ids(prompt,**kwargs))
    def stream(self,prompt,**kwargs):
        ids=self.prompt_ids(prompt); device_ids=torch.tensor([ids],dtype=torch.long,device=self.device)
        max_new_tokens=int(kwargs.get("max_new_tokens",128)); temperature=float(kwargs.get("temperature",0.8)); top_k=int(kwargs.get("top_k",40))
        if max_new_tokens<1 or temperature<=0: raise ValueError("Generation settings must be positive")
        previous=self.tokenizer.decode(ids)
        with torch.inference_mode():
            for _ in range(max_new_tokens):
                logits=self.model(device_ids[:,-self.config.max_seq_len:]).logits[:,-1,:]/temperature
                if top_k>0:
                    values,_=torch.topk(logits,min(top_k,logits.size(-1))); logits=logits.masked_fill(logits<values[:,-1:],-float("inf"))
                nxt=torch.multinomial(torch.softmax(logits,dim=-1),1); token_id=int(nxt.item()); device_ids=torch.cat((device_ids,nxt),dim=1)
                current=self.tokenizer.decode(device_ids[0].tolist())
                delta=current[len(previous):] if current.startswith(previous) else current
                previous=current
                if delta: yield delta
                if token_id==self.tokenizer.eos_token_id: break