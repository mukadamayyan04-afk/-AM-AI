"""Public tokenizer API for AM NOVARA's native BPE implementation."""
from pathlib import Path
from typing import Iterable
import hashlib
from .bpe import NovaraCodec, train_bpe, DEFAULT_FIELDS


class NovaraTokenizer(NovaraCodec):
    def __init__(self, tokenizer_path: str | Path):
        super().__init__(tokenizer_path)
        self.pad_token_id = self.pad_id
        self.unk_token_id = self.unknown_id
        self.bos_token_id = self.bos_id
        self.eos_token_id = self.eos_id
        self.sep_token_id = self.sep_id
        self.user_token_id = self.user_id
        self.assistant_token_id = self.assistant_id
        self.sha256 = hashlib.sha256(self.path.read_bytes()).hexdigest()
        self.format = "novara-byte-bpe-v2" if not self._legacy else "legacy-external"

    def metadata(self) -> dict:
        """Stable tokenizer identity embedded in encoded-data and model checkpoints."""
        return {
            "format": self.format,
            "sha256": self.sha256,
            "vocab_size": self.vocab_size,
            "special_token_ids": {
                "pad": self.pad_token_id,
                "unk": self.unk_token_id,
                "bos": self.bos_token_id,
                "eos": self.eos_token_id,
                "sep": self.sep_token_id,
                "user": self.user_token_id,
                "assistant": self.assistant_token_id,
            },
        }


def validate_tokenizer_config(tokenizer: NovaraTokenizer, config) -> dict:
    """Fail closed unless tokenizer IDs and model embedding vocabulary agree."""
    if tokenizer.vocab_size != config.vocab_size:
        raise ValueError(
            f"Tokenizer vocab_size={tokenizer.vocab_size} does not match "
            f"model config vocab_size={config.vocab_size}"
        )
    expected = {"pad": 0, "unk": 1, "bos": 2, "eos": 3, "sep": 4, "user": 5, "assistant": 6}
    actual = tokenizer.metadata()["special_token_ids"]
    if actual != expected:
        raise ValueError(f"NOVARA special-token ID mismatch: expected {expected}, got {actual}")
    return tokenizer.metadata()


def train_tokenizer(corpus_paths: Iterable[str | Path], output_path: str | Path,
                    vocab_size: int = 32000, min_frequency: int = 2,
                    field_keys: Iterable[str] = DEFAULT_FIELDS):
    return train_bpe(corpus_paths, output_path, vocab_size, min_frequency, field_keys)