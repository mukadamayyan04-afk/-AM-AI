"""Native PyTorch inference runtime with sampling controls and incremental KV cache."""
import torch
from ..config import NovaraConfig
from ..model import NovaraModel
from ..tokenizer import NovaraTokenizer
from ..training.checkpoint import load_checkpoint
from .generation import GenerationConfig, sample_next_token


class NovaraRuntime:
    def __init__(self, checkpoint, tokenizer_path, device="auto", quantize=False):
        if device == "auto":
            device = "cuda" if torch.cuda.is_available() else "cpu"
        if device.startswith("cuda") and not torch.cuda.is_available():
            raise RuntimeError("CUDA requested but unavailable")
        self.device = torch.device(device)
        payload = torch.load(checkpoint, map_location="cpu", weights_only=False)
        self.config = NovaraConfig(**payload["config"])
        self.tokenizer = NovaraTokenizer(tokenizer_path)
        if self.tokenizer.vocab_size != self.config.vocab_size:
            raise ValueError("Tokenizer vocabulary mismatch")
        self.model = NovaraModel(self.config)
        load_checkpoint(checkpoint, self.model, map_location="cpu", restore_random=False)
        self.quantized = False
        if quantize:
            if self.device.type != "cpu":
                raise ValueError("Dynamic INT8 quantization is CPU-only")
            self.model = torch.ao.quantization.quantize_dynamic(
                self.model, {torch.nn.Linear}, dtype=torch.qint8)
            self.quantized = True
        self.model.to(self.device).eval()

    def prompt_ids(self, prompt):
        ids = self.tokenizer.encode(prompt)
        return ids or [self.tokenizer.bos_token_id]

    def _config(self, max_new_tokens, temperature, top_k, top_p,
                repetition_penalty, seed):
        return GenerationConfig(max_new_tokens=max_new_tokens, temperature=temperature,
                                top_k=top_k, top_p=top_p,
                                repetition_penalty=repetition_penalty, seed=seed).validate()

    def _generator(self, config):
        if config.seed is None:
            return None
        generator = torch.Generator(device=self.device)
        generator.manual_seed(config.seed)
        return generator

    def _next_token(self, history, cache, config, generator):
        """Run one decode step, rebuilding the bounded cache at context rollover."""
        max_len = self.config.max_seq_len
        if cache is None:
            input_ids = history[:, -max_len:]
            past = None
        else:
            cached_len = cache[0][0].size(-2)
            if cached_len >= max_len:
                input_ids = history[:, -max_len:]
                past = None
            else:
                input_ids = history[:, -1:]
                past = cache
        output = self.model(input_ids, past_key_values=past, use_cache=True)
        logits = output.logits[:, -1, :]
        token = sample_next_token(logits, history, config, generator)
        return token, output.past_key_values

    @torch.inference_mode()
    def generate_ids(self, prompt, max_new_tokens=128, temperature=0.8, top_k=40,
                     top_p=1.0, repetition_penalty=1.0, seed=None, stop_on_eos=True):
        config = self._config(max_new_tokens, temperature, top_k, top_p,
                              repetition_penalty, seed)
        history = torch.tensor([self.prompt_ids(prompt)], dtype=torch.long, device=self.device)
        generator = self._generator(config)
        cache = None
        for _ in range(config.max_new_tokens):
            nxt, cache = self._next_token(history, cache, config, generator)
            token_id = int(nxt.item())
            history = torch.cat((history, nxt), dim=1)
            if stop_on_eos and token_id == self.tokenizer.eos_token_id:
                break
        return history[0].tolist()

    def generate(self, prompt, **kwargs):
        return self.tokenizer.decode(self.generate_ids(prompt, **kwargs))

    def stream(self, prompt, **kwargs):
        config = self._config(kwargs.get("max_new_tokens", 128),
                              kwargs.get("temperature", 0.8),
                              kwargs.get("top_k", 40),
                              kwargs.get("top_p", 1.0),
                              kwargs.get("repetition_penalty", 1.0),
                              kwargs.get("seed"))
        stop_on_eos = kwargs.get("stop_on_eos", True)
        history = torch.tensor([self.prompt_ids(prompt)], dtype=torch.long, device=self.device)
        generator = self._generator(config)
        cache = None
        previous = self.tokenizer.decode(history[0].tolist())
        with torch.inference_mode():
            for _ in range(config.max_new_tokens):
                nxt, cache = self._next_token(history, cache, config, generator)
                token_id = int(nxt.item())
                history = torch.cat((history, nxt), dim=1)
                current = self.tokenizer.decode(history[0].tolist())
                delta = current[len(previous):] if current.startswith(previous) else current
                previous = current
                if delta:
                    yield delta
                if stop_on_eos and token_id == self.tokenizer.eos_token_id:
                    break

    @torch.inference_mode()
    def generate_batch(self, prompts, max_new_tokens=128, temperature=0.8, top_k=40,
                       top_p=1.0, repetition_penalty=1.0, seed=None, stop_on_eos=True):
        """Batched autoregressive generation for up to eight equal-length prompts.

        Equal tokenized lengths keep RoPE positions and per-layer KV cache aligned.
        This is bounded static batching, not a continuous request scheduler.
        """
        if not isinstance(prompts, list) or not 1 <= len(prompts) <= 8:
            raise ValueError("prompts must contain 1 to 8 items")
        if any(not isinstance(p, str) or not p.strip() or len(p) > 12000 for p in prompts):
            raise ValueError("each prompt must be non-empty and at most 12000 characters")
        config = self._config(max_new_tokens, temperature, top_k, top_p,
                              repetition_penalty, seed)
        rows = [self.prompt_ids(p)[-self.config.max_seq_len:] for p in prompts]
        lengths = {len(row) for row in rows}
        if len(lengths) != 1:
            raise ValueError("batched prompts must have equal tokenized lengths")
        history = torch.tensor(rows, dtype=torch.long, device=self.device)
        generator = self._generator(config)
        cache = None
        finished = torch.zeros((len(rows),), dtype=torch.bool, device=self.device)
        eos_id = self.tokenizer.eos_token_id
        for _ in range(config.max_new_tokens):
            if cache is None:
                input_ids, past = history[:, -self.config.max_seq_len:], None
            elif cache[0][0].size(-2) < self.config.max_seq_len:
                input_ids, past = history[:, -1:], cache
            else:
                input_ids, past = history[:, -self.config.max_seq_len:], None
            output = self.model(input_ids, past_key_values=past, use_cache=True)
            cache = output.past_key_values
            next_ids = sample_next_token(output.logits[:, -1, :], history, config, generator)
            if stop_on_eos:
                eos_fill = torch.full_like(next_ids, eos_id)
                next_ids = torch.where(finished[:, None], eos_fill, next_ids)
                finished = finished | next_ids[:, 0].eq(eos_id)
            history = torch.cat((history, next_ids), dim=1)
            if stop_on_eos and bool(finished.all()):
                break
        results = []
        for row in history.tolist():
            if stop_on_eos and eos_id in row:
                row = row[:row.index(eos_id) + 1]
            results.append(self.tokenizer.decode(row))
        return results
