"""Supervised instruction fine-tuning with assistant-only loss masking."""
import argparse
import json
import math
import random
import os
import tempfile
from pathlib import Path

import torch
from torch.nn.utils import clip_grad_norm_

from ..config import NovaraConfig
from ..model import NovaraModel
from ..tokenizer import NovaraTokenizer
from .checkpoint import save_checkpoint, load_checkpoint
from .sft_governance import validate_sft_admission, sha256_file


class SFTDataset:
    def __init__(self, path, max_seq_len, vocab_size=None):
        self.rows = []
        with Path(path).open(encoding="utf-8") as stream:
            for line_no, line in enumerate(stream, 1):
                if not line.strip():
                    continue
                try:
                    row = json.loads(line)
                    x, y = row["input_ids"], row["labels"]
                except (json.JSONDecodeError, KeyError, TypeError) as exc:
                    raise ValueError(f"Invalid SFT row at {path}:{line_no}") from exc
                if not isinstance(x, list) or not isinstance(y, list) or len(x) != len(y) or not x:
                    raise ValueError(f"Invalid SFT arrays at {path}:{line_no}")
                if len(x) > max_seq_len or any(type(t) is not int or t < 0 or
                        (vocab_size is not None and t >= vocab_size) for t in x):
                    raise ValueError(f"Invalid input token IDs/length at {path}:{line_no}")
                if any(type(t) is not int or (t != -100 and
                        (t < 0 or (vocab_size is not None and t >= vocab_size))) for t in y):
                    raise ValueError(f"Invalid label IDs at {path}:{line_no}")
                if not any(t != -100 for t in y):
                    raise ValueError(f"No supervised assistant tokens at {path}:{line_no}")
                self.rows.append((x, y))
        if not self.rows:
            raise ValueError("SFT dataset is empty")

    def batch(self, indices, pad_id, device, max_len):
        xs, ys = [], []
        for i in indices:
            x, y = self.rows[i]
            n = min(len(x), max_len)
            xs.append(x[:n] + [pad_id] * (max_len - n))
            ys.append(y[:n] + [-100] * (max_len - n))
        return (torch.tensor(xs, dtype=torch.long, device=device),
                torch.tensor(ys, dtype=torch.long, device=device))


def _evaluate(model, dataset, tokenizer, device, batch_size, max_batches=None):
    model.eval()
    weighted_loss = 0.0
    supervised_tokens = 0
    with torch.no_grad():
        limit = len(dataset.rows) if max_batches is None else min(len(dataset.rows), batch_size * max_batches)
        for start in range(0, limit, batch_size):
            indices = list(range(start, min(start + batch_size, limit)))
            x, y = dataset.batch(indices, tokenizer.pad_token_id, device, model.config.max_seq_len)
            token_count = int((y != -100).sum().item())
            if token_count:
                weighted_loss += float(model(x, y).loss.item()) * token_count
                supervised_tokens += token_count
    if not supervised_tokens:
        raise ValueError("Validation dataset produced no supervised assistant tokens")
    return weighted_loss / supervised_tokens


def train_sft(config, train_jsonl, tokenizer_json, output_dir, max_steps=500,
              batch_size=4, learning_rate=5e-5, eval_jsonl=None, save_interval=100,
              resume=None, seed=2026, require_cuda=False, grad_accum=1,
              eval_interval=None, grad_clip=1.0, base_checkpoint=None,
              manifest_path=None, approvals_path="data/sft_rights_approvals.json",
              allow_random_init=False, allow_unreviewed_data=False):
    eval_interval = save_interval if eval_interval is None else eval_interval
    integer_settings = (max_steps, batch_size, save_interval, grad_accum, eval_interval)
    if any(type(value) is not int or value < 1 for value in integer_settings):
        raise ValueError("Training steps, batch sizes and intervals must be positive integers")
    if not math.isfinite(learning_rate) or learning_rate <= 0 or not math.isfinite(grad_clip) or grad_clip <= 0:
        raise ValueError("Learning rate and grad_clip must be finite positive numbers")
    if require_cuda and not torch.cuda.is_available():
        raise RuntimeError("CUDA is required for SFT, but no CUDA device is available.")
    random.seed(seed)
    torch.manual_seed(seed)
    device = torch.device("cuda" if torch.cuda.is_available() else "cpu")
    if device.type == "cuda":
        torch.cuda.manual_seed_all(seed)
        torch.backends.cuda.matmul.allow_tf32 = True
    tokenizer = NovaraTokenizer(tokenizer_json)
    if tokenizer.vocab_size != config.vocab_size:
        raise ValueError("Tokenizer/model vocabulary mismatch")
    identity = tokenizer.metadata()
    if not allow_unreviewed_data:
        if not eval_jsonl:
            raise ValueError("A disjoint held-out validation JSONL is required for production SFT")
        if not manifest_path:
            manifest_path = str(train_jsonl) + ".manifest.json"
        admission = validate_sft_admission(train_jsonl, eval_jsonl, identity,
                                           manifest_path, approvals_path)
    else:
        admission = {"admitted": False, "reason": "explicit smoke-test override"}
    train_data = SFTDataset(train_jsonl, config.max_seq_len, config.vocab_size)
    val_data = SFTDataset(eval_jsonl, config.max_seq_len, config.vocab_size) if eval_jsonl else None
    model = NovaraModel(config).to(device)
    base_checkpoint_sha256 = None
    if base_checkpoint:
        base_checkpoint_sha256 = sha256_file(base_checkpoint)
        base_state = load_checkpoint(base_checkpoint, model, map_location=device, restore_random=False,
                                     expected_tokenizer_metadata=identity)
        if base_state.get("config") != config.to_dict():
            raise ValueError("Base checkpoint model configuration does not match the active SFT config")
    elif not allow_random_init and not resume:
        raise ValueError("A trained NOVARA base checkpoint is required; use allow_random_init only for smoke tests")
    optimizer = torch.optim.AdamW(model.parameters(), lr=learning_rate, betas=(0.9, 0.95), weight_decay=0.01)
    start, best_val = 0, float("inf")
    out = Path(output_dir)
    out.mkdir(parents=True, exist_ok=True)
    if resume:
        state = load_checkpoint(resume, model, optimizer, map_location=device, restore_random=True,
                                expected_tokenizer_metadata=identity)
        if state.get("config") != config.to_dict():
            raise ValueError("Resume checkpoint model configuration does not match the active SFT config")
        prior_extra = state.get("extra") or {}
        prior_admission = prior_extra.get("sft_admission")
        if not allow_unreviewed_data and prior_admission != admission:
            raise ValueError("Resume checkpoint SFT data/approval identity differs from the active run")
        prior_base_sha = prior_extra.get("base_checkpoint_sha256")
        if base_checkpoint_sha256 is not None and prior_base_sha != base_checkpoint_sha256:
            raise ValueError("Resume checkpoint was fine-tuned from a different base checkpoint")
        if base_checkpoint_sha256 is None:
            base_checkpoint_sha256 = prior_base_sha
        start = int(state["step"])
        if start >= max_steps:
            raise ValueError("max_steps must be greater than the resume checkpoint step")
        saved_best = state.get("best_val_loss")
        best_val = saved_best if saved_best is not None else best_val
    history = out / "sft_metrics.jsonl"
    for step in range(start, max_steps):
        model.train()
        optimizer.zero_grad(set_to_none=True)
        running = 0.0
        for _ in range(grad_accum):
            indices = [random.randrange(len(train_data.rows)) for _ in range(batch_size)]
            x, y = train_data.batch(indices, tokenizer.pad_token_id, device, config.max_seq_len)
            if not bool((y != -100).any()):
                raise ValueError("SFT batch contains no assistant target tokens")
            loss = model(x, y).loss / grad_accum
            if not torch.isfinite(loss):
                raise FloatingPointError("Non-finite SFT loss")
            loss.backward()
            running += float(loss.detach().item())
        grad_norm = float(clip_grad_norm_(model.parameters(), grad_clip).item())
        if not math.isfinite(grad_norm):
            raise FloatingPointError("Non-finite SFT gradient norm")
        optimizer.step()
        completed = step + 1
        record = {"step": completed, "train_loss": running, "grad_norm": grad_norm,
                  "learning_rate": optimizer.param_groups[0]["lr"],
                  "examples_seen": completed * batch_size * grad_accum}
        if val_data and (completed % eval_interval == 0 or completed == max_steps):
            val_loss = _evaluate(model, val_data, tokenizer, device, batch_size)
            record["validation_loss"] = val_loss
            record["validation_perplexity"] = float(torch.exp(torch.tensor(min(20.0, val_loss))).item())
            if val_loss < best_val:
                best_val = val_loss
                save_checkpoint(out / "best-sft.pt", model, optimizer, None, completed, config,
                                best_val, extra={"stage": "instruction-sft",
                                                "base_checkpoint_sha256": base_checkpoint_sha256,
                                                "sft_admission": admission}, tokenizer_metadata=identity)
        if completed % save_interval == 0 or completed == max_steps:
            save_checkpoint(out / "latest-sft.pt", model, optimizer, None, completed, config,
                            best_val if best_val != float("inf") else None,
                            extra={"stage": "instruction-sft", "base_checkpoint_sha256": base_checkpoint_sha256,
                                   "sft_admission": admission}, tokenizer_metadata=identity)
        with history.open("a", encoding="utf-8") as stream:
            stream.write(json.dumps(record) + "\n")
        if completed % eval_interval == 0 or completed == max_steps:
            print(json.dumps(record), flush=True)
    completed_steps = max(0, max_steps - start)
    result = {"schema_version": 1, "status": "sft_training_completed", "device": str(device),
              "cuda_device_name": torch.cuda.get_device_name(0) if device.type == "cuda" else None,
              "torch_version": torch.__version__, "steps": completed_steps,
              "steps_completed": completed_steps, "global_step": max_steps,
              "examples": len(train_data.rows), "parameters": model.parameter_count(),
              "best_validation_loss": None if best_val == float("inf") else best_val,
              "checkpoint": str(out / "latest-sft.pt"),
              "checkpoint_sha256": sha256_file(out / "latest-sft.pt"),
              "base_checkpoint_sha256": base_checkpoint_sha256,
              "train_jsonl_sha256": sha256_file(train_jsonl),
              "validation_jsonl_sha256": sha256_file(eval_jsonl) if eval_jsonl else None,
              "sft_admission": admission, "model_config": config.to_dict(), "seed": seed,
              "batch_size": batch_size, "gradient_accumulation": grad_accum,
              "learning_rate": learning_rate, "gradient_clip": grad_clip,
              "max_steps": max_steps, "eval_interval": eval_interval,
              "save_interval": save_interval}
    fd, temporary_name = tempfile.mkstemp(prefix="sft-run-report.", suffix=".tmp", dir=out)
    try:
        with os.fdopen(fd, "w", encoding="utf-8") as stream:
            json.dump(result, stream, indent=2, ensure_ascii=False, allow_nan=False)
            stream.flush(); os.fsync(stream.fileno())
        os.replace(temporary_name, out / "sft_run_report.json")
    except Exception:
        try: os.unlink(temporary_name)
        except FileNotFoundError: pass
        raise
    return result


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--config", default="configs/novara-base.json")
    p.add_argument("--train-jsonl", required=True); p.add_argument("--tokenizer", required=True)
    p.add_argument("--output-dir", default="runs/novara-sft"); p.add_argument("--max-steps", type=int, default=500)
    p.add_argument("--batch-size", type=int, default=4); p.add_argument("--grad-accum", type=int, default=1)
    p.add_argument("--learning-rate", type=float, default=5e-5); p.add_argument("--eval-jsonl")
    p.add_argument("--eval-interval", type=int, default=100); p.add_argument("--save-interval", type=int, default=100)
    p.add_argument("--grad-clip", type=float, default=1.0); p.add_argument("--resume")
    p.add_argument("--require-cuda", action="store_true")
    p.add_argument("--base-checkpoint")
    p.add_argument("--manifest")
    p.add_argument("--approvals", default="data/sft_rights_approvals.json")
    p.add_argument("--allow-random-init", action="store_true", help="Smoke tests only; never use for a real SFT run")
    p.add_argument("--allow-unreviewed-data", action="store_true", help="Smoke tests only; bypasses source approval admission")
    a = p.parse_args()
    cfg = NovaraConfig.from_json(a.config)
    result = train_sft(cfg, a.train_jsonl, a.tokenizer, a.output_dir, a.max_steps,
                       a.batch_size, a.learning_rate, a.eval_jsonl, a.save_interval,
                       a.resume, require_cuda=a.require_cuda, grad_accum=a.grad_accum,
                       eval_interval=a.eval_interval, grad_clip=a.grad_clip,
                       base_checkpoint=a.base_checkpoint, manifest_path=a.manifest,
                       approvals_path=a.approvals, allow_random_init=a.allow_random_init,
                       allow_unreviewed_data=a.allow_unreviewed_data)
    print(json.dumps(result, indent=2))


if __name__ == "__main__":
    main()