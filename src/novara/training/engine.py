"""Pretraining loop for packed next-token prediction."""
import json
import math
import time
from pathlib import Path
import numpy as np
import torch
from torch.nn.utils import clip_grad_norm_
from .checkpoint import save_checkpoint, load_checkpoint
from ..tokenizer import NovaraTokenizer, validate_tokenizer_config


class TokenStream:
    def __init__(self, path, device, vocab_size=None):
        self.path = Path(path)
        if not self.path.exists():
            raise FileNotFoundError(self.path)
        self.tokens = np.memmap(self.path, dtype=np.uint32, mode="r")
        self.device = device
        if len(self.tokens) < 2:
            raise ValueError(f"Token stream {path} needs at least 2 tokens")
        if vocab_size is not None:
            minimum, maximum = int(self.tokens.min()), int(self.tokens.max())
            if minimum < 0 or maximum >= vocab_size:
                raise ValueError(
                    f"Token stream {path} contains IDs in [{minimum}, {maximum}], "
                    f"outside model vocabulary [0, {vocab_size - 1}]"
                )

    def batch(self, batch_size, seq_len):
        max_start = len(self.tokens) - seq_len - 1
        if max_start < 0:
            raise ValueError(f"{self.path} has {len(self.tokens)} tokens; need at least {seq_len + 1}")
        starts = np.random.randint(0, max_start + 1, size=batch_size)
        x = np.stack([self.tokens[s:s + seq_len] for s in starts]).astype(np.int64)
        y = np.stack([self.tokens[s + 1:s + seq_len + 1] for s in starts]).astype(np.int64)
        return (torch.from_numpy(x).to(self.device, non_blocking=True),
                torch.from_numpy(y).to(self.device, non_blocking=True))


def cosine_lr(step, warmup_steps, max_steps, min_ratio=0.1):
    if step < warmup_steps:
        return max(1, step + 1) / max(1, warmup_steps)
    progress = min(1.0, (step - warmup_steps) / max(1, max_steps - warmup_steps))
    return min_ratio + (1 - min_ratio) * 0.5 * (1 + math.cos(math.pi * progress))


@torch.no_grad()
def estimate_loss(model, stream, batch_size, seq_len, batches, device, amp_dtype=None):
    model.eval()
    values = []
    for _ in range(batches):
        x, y = stream.batch(batch_size, seq_len)
        enabled = amp_dtype is not None and device.type in {"cuda", "cpu"}
        with torch.autocast(device_type=device.type, dtype=amp_dtype, enabled=enabled):
            values.append(float(model(x, y).loss.item()))
    model.train()
    return sum(values) / max(1, len(values))


def train(config, train_bin, val_bin, tokenizer_json, output_dir,
          max_steps=1000, batch_size=8, grad_accum=4, learning_rate=3e-4,
          min_lr_ratio=0.1, warmup_steps=50, eval_interval=100,
          eval_batches=10, save_interval=100, weight_decay=0.1,
          grad_clip=1.0, resume=None, seed=1337, amp="auto", require_cuda=False):
    if max_steps < 1 or batch_size < 1 or grad_accum < 1:
        raise ValueError("max_steps, batch_size and grad_accum must be positive")
    if eval_interval < 1 or save_interval < 1:
        raise ValueError("eval_interval and save_interval must be positive")
    torch.manual_seed(seed)
    np.random.seed(seed)
    if torch.cuda.is_available():
        torch.cuda.manual_seed_all(seed)
    if require_cuda and not torch.cuda.is_available():
        raise RuntimeError("CUDA is required for this run, but no CUDA device is available.")
    device = torch.device("cuda" if torch.cuda.is_available() else "cpu")
    if device.type == "cuda":
        torch.backends.cuda.matmul.allow_tf32 = True
    tokenizer = NovaraTokenizer(tokenizer_json)
    tokenizer_metadata = validate_tokenizer_config(tokenizer, config)
    from ..model import NovaraModel
    model = NovaraModel(config).to(device)
    optimizer = torch.optim.AdamW(model.parameters(), lr=learning_rate,
                                  betas=(0.9, 0.95), weight_decay=weight_decay)
    scheduler = torch.optim.lr_scheduler.LambdaLR(
        optimizer, lr_lambda=lambda s: cosine_lr(s, warmup_steps, max_steps, min_lr_ratio)
    )
    train_stream = TokenStream(train_bin, device, config.vocab_size)
    val_stream = TokenStream(val_bin, device, config.vocab_size)
    amp_dtype = None
    if amp in {"auto", "bf16"} and device.type == "cuda" and torch.cuda.is_bf16_supported():
        amp_dtype = torch.bfloat16
    elif amp in {"auto", "fp16"} and device.type == "cuda":
        amp_dtype = torch.float16
    scaler = torch.amp.GradScaler("cuda", enabled=(amp_dtype == torch.float16 and device.type == "cuda"))
    start_step, best_val = 0, float("inf")
    out = Path(output_dir)
    out.mkdir(parents=True, exist_ok=True)
    if resume:
        state = load_checkpoint(resume, model, optimizer, scheduler=scheduler, scaler=scaler,
                                map_location=device, restore_random=True,
                                expected_tokenizer_metadata=tokenizer_metadata)
        start_step = int(state["step"])
        best_val = state.get("best_val_loss") or best_val
    history_path = out / "metrics.jsonl"
    started = time.time()
    model.train()
    for step in range(start_step, max_steps):
        optimizer.zero_grad(set_to_none=True)
        running = 0.0
        for _ in range(grad_accum):
            x, y = train_stream.batch(batch_size, config.max_seq_len)
            enabled = amp_dtype is not None
            with torch.autocast(device_type=device.type, dtype=amp_dtype or torch.float32,
                                enabled=enabled):
                loss = model(x, y).loss / grad_accum
            scaler.scale(loss).backward()
            running += float(loss.detach().item())
        scaler.unscale_(optimizer)
        grad_norm = float(clip_grad_norm_(model.parameters(), grad_clip).item())
        if not math.isfinite(grad_norm):
            raise FloatingPointError("Non-finite gradient norm; refusing optimizer step")
        scaler.step(optimizer)
        scaler.update()
        scheduler.step()
        completed = step + 1
        record = {"step": completed, "train_loss": running,
                  "learning_rate": optimizer.param_groups[0]["lr"],
                  "grad_norm": grad_norm, "tokens_seen": completed * batch_size * grad_accum * config.max_seq_len}
        if completed % eval_interval == 0 or completed == max_steps:
            val_loss = estimate_loss(model, val_stream, batch_size, config.max_seq_len,
                                     eval_batches, device, amp_dtype)
            record["validation_loss"] = val_loss
            record["perplexity"] = math.exp(min(20, val_loss))
            if val_loss < best_val:
                best_val = val_loss
                save_checkpoint(out / "best.pt", model, optimizer, scheduler, completed,
                                config, best_val, scaler, {"tokenizer": str(tokenizer_json)},
                                tokenizer_metadata=tokenizer_metadata)
        if completed % save_interval == 0 or completed == max_steps:
            save_checkpoint(out / "latest.pt", model, optimizer, scheduler, completed,
                            config, best_val, scaler, {"tokenizer": str(tokenizer_json)},
                            tokenizer_metadata=tokenizer_metadata)
        with history_path.open("a", encoding="utf-8") as f:
            f.write(json.dumps(record) + "\n")
        if completed % max(1, eval_interval) == 0 or completed == max_steps:
            print(json.dumps({**record, "elapsed_seconds": round(time.time() - started, 1)}), flush=True)
    return {"device": str(device), "steps": max_steps, "best_validation_loss": best_val,
            "checkpoint_dir": str(out), "parameters": model.parameter_count()}


def main():
    import argparse
    from ..config import NovaraConfig
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--config", default="configs/novara-base.json")
    p.add_argument("--train-bin", required=True); p.add_argument("--val-bin", required=True)
    p.add_argument("--tokenizer", required=True); p.add_argument("--output-dir", default="runs/novara-base")
    p.add_argument("--max-steps", type=int, default=1000); p.add_argument("--batch-size", type=int, default=8)
    p.add_argument("--grad-accum", type=int, default=4); p.add_argument("--learning-rate", type=float, default=3e-4)
    p.add_argument("--warmup-steps", type=int, default=50); p.add_argument("--eval-interval", type=int, default=100)
    p.add_argument("--eval-batches", type=int, default=10); p.add_argument("--save-interval", type=int, default=100)
    p.add_argument("--resume"); p.add_argument("--seed", type=int, default=1337)
    p.add_argument("--amp", choices=["auto", "none", "bf16", "fp16"], default="auto")
    p.add_argument("--require-cuda", action="store_true", help="Refuse to fall back to CPU.")
    a = p.parse_args()
    cfg = NovaraConfig.from_json(a.config)
    print(json.dumps(train(cfg, a.train_bin, a.val_bin, a.tokenizer, a.output_dir,
        a.max_steps, a.batch_size, a.grad_accum, a.learning_rate, warmup_steps=a.warmup_steps,
        eval_interval=a.eval_interval, eval_batches=a.eval_batches, save_interval=a.save_interval,
        resume=a.resume, seed=a.seed, amp=a.amp, require_cuda=a.require_cuda), indent=2))


if __name__ == "__main__":
    main()