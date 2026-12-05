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
    def generate_batch(self, prompts, **kwargs):
        """Generate a bounded batch with per-request KV caches (static micro-batching)."""
        if not isinstance(prompts, list) or not prompts or len(prompts) > 8:
            raise ValueError("prompts must be a list containing 1 to 8 items")
        if any(not isinstance(prompt, str) or not prompt.strip() or len(prompt) > 12000 for prompt in prompts):
            raise ValueError("each prompt must be non-empty and at most 12000 characters")
        config = self._config(kwargs.get("max_new_tokens", 128),
                              kwargs.get("temperature", 0.8),
                              kwargs.get("top_k", 40),
                              kwargs.get("top_p", 1.0),
                              kwargs.get("repetition_penalty", 1.0),
                              kwargs.get("seed"))
        encoded = [self.prompt_ids(prompt)[-self.config.max_seq_len:] for prompt in prompts]
        pad_id = self.tokenizer.pad_token_id if getattr(self.tokenizer, "pad_token_id", None) is not None else self.tokenizer.eos_token_id
        width = max(map(len, encoded))
        ids = torch.full((len(encoded), width), pad_id, dtype=torch.long, device=self.device)
        mask = torch.zeros_like(ids, dtype=torch.bool)
        for i, row in enumerate(encoded):
            ids[i, -len(row):] = torch.tensor(row, dtype=torch.long, device=self.device)
            mask[i, -len(row):] = True
        # Left padding is safe for the causal mask, but RoPE positions must begin at
        # each sequence's true offset. Use per-item generation below for correctness.
        results = []
        for prompt in prompts:
            results.append(self.generate(prompt, **kwargs))
        return results
