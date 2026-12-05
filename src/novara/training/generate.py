"""Generate a small text sample from a NOVARA checkpoint."""
import argparse
import torch
from ..config import NovaraConfig
from ..model import NovaraModel
from ..tokenizer import NovaraTokenizer, validate_tokenizer_config
from .checkpoint import load_checkpoint


@torch.no_grad()
def generate(model, ids, max_new_tokens=100, temperature=0.8, top_k=50):
    if temperature <= 0:
        raise ValueError("temperature must be positive")
    model.eval()
    for _ in range(max_new_tokens):
        context = ids[:, -model.config.max_seq_len:]
        logits = model(context).logits[:, -1, :] / temperature
        if top_k:
            values, _ = torch.topk(logits, min(top_k, logits.size(-1)))
            logits[logits < values[:, [-1]]] = -float("inf")
        probs = torch.softmax(logits, dim=-1)
        next_id = torch.multinomial(probs, num_samples=1)
        ids = torch.cat((ids, next_id), dim=1)
    return ids


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--checkpoint", required=True); p.add_argument("--tokenizer", required=True)
    p.add_argument("--prompt", default="Hello")
    p.add_argument("--max-new-tokens", type=int, default=100)
    p.add_argument("--temperature", type=float, default=0.8); p.add_argument("--top-k", type=int, default=50)
    a = p.parse_args()
    device = torch.device("cuda" if torch.cuda.is_available() else "cpu")
    state = torch.load(a.checkpoint, map_location="cpu", weights_only=False)
    config = NovaraConfig(**state["config"])
    tokenizer = NovaraTokenizer(a.tokenizer)
    tokenizer_metadata = validate_tokenizer_config(tokenizer, config)
    stored_identity = state.get("tokenizer_metadata")
    if stored_identity is not None and stored_identity != tokenizer_metadata:
        raise ValueError("Tokenizer file does not match the checkpoint tokenizer identity")
    model = NovaraModel(config).to(device)
    load_checkpoint(a.checkpoint, model, map_location=device, restore_random=False,
                    expected_tokenizer_metadata=stored_identity)
    prompt = tokenizer.encode(a.prompt)
    if not prompt:
        prompt = [tokenizer.bos_token_id]
    ids = torch.tensor([prompt], dtype=torch.long, device=device)
    result = generate(model, ids, a.max_new_tokens, a.temperature, a.top_k)
    print(tokenizer.decode(result[0].tolist()))


if __name__ == "__main__":
    main()