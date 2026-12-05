"""Command-line inference for a local NOVARA checkpoint."""
import argparse
from .runtime import NovaraRuntime

def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--checkpoint",required=True); p.add_argument("--tokenizer",required=True)
    p.add_argument("--prompt",required=True); p.add_argument("--device",default="auto")
    p.add_argument("--max-new-tokens",type=int,default=128); p.add_argument("--temperature",type=float,default=0.8)
    p.add_argument("--top-k",type=int,default=40); p.add_argument("--quantize",action="store_true")
    a=p.parse_args(); runtime=NovaraRuntime(a.checkpoint,a.tokenizer,a.device,a.quantize)
    print(runtime.generate(a.prompt,max_new_tokens=a.max_new_tokens,temperature=a.temperature,top_k=a.top_k))
if __name__=="__main__": main()