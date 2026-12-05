import json
from pathlib import Path
import numpy as np
import pytest
import torch
from novara.config import NovaraConfig
from novara.model import NovaraModel
from novara.training.checkpoint import save_checkpoint, load_checkpoint
from novara.training.data import encode_jsonl
from novara.training.engine import TokenStream, cosine_lr
from novara.training.generate import generate
from novara.tokenizer import train_tokenizer, NovaraTokenizer


def tiny_config(vocab_size=512):
    return NovaraConfig(vocab_size=vocab_size, max_seq_len=8, d_model=32,
                        n_layers=2, n_heads=4, mlp_hidden_dim=64)


def test_checkpoint_roundtrip(tmp_path):
    cfg = tiny_config()
    model = NovaraModel(cfg)
    opt = torch.optim.AdamW(model.parameters(), lr=1e-3)
    path = tmp_path / "ckpt.pt"
    save_checkpoint(path, model, opt, None, 7, cfg, 2.5)
    restored = NovaraModel(cfg)
    state = load_checkpoint(path, restored, map_location="cpu", restore_random=False)
    assert state["step"] == 7
    for key, value in model.state_dict().items():
        assert torch.equal(value, restored.state_dict()[key])


def test_token_stream_and_lr(tmp_path):
    path = tmp_path / "tokens.bin"
    np.arange(80, dtype=np.uint32).tofile(path)
    stream = TokenStream(path, torch.device("cpu"))
    x, y = stream.batch(3, 8)
    assert x.shape == y.shape == (3, 8)
    assert torch.equal(y[:, :-1], x[:, 1:])
    assert cosine_lr(0, 10, 100) > 0
    assert cosine_lr(100, 10, 100) == pytest.approx(0.1)


def test_jsonl_encode_and_generate(tmp_path):
    corpus = tmp_path / "corpus.txt"
    corpus.write_text("A sufficiently long sentence for tokenizer training. नमस्ते दुनिया।\n" * 5, encoding="utf-8")
    tokenizer_path = tmp_path / "tokenizer.json"
    train_tokenizer([corpus], tokenizer_path, vocab_size=512, min_frequency=1)
    source = tmp_path / "data.jsonl"
    source.write_text(json.dumps({"text": "A sufficiently long sentence for training."}) + "\n", encoding="utf-8")
    output = tmp_path / "tokens.bin"
    manifest = encode_jsonl(str(source), str(tokenizer_path), str(output))
    assert manifest["token_count"] > 0
    tokenizer = NovaraTokenizer(tokenizer_path)
    model = NovaraModel(tiny_config(tokenizer.vocab_size))
    ids = torch.tensor([tokenizer.encode("A sufficiently")], dtype=torch.long)
    generated = generate(model, ids, max_new_tokens=2, top_k=10)
    assert generated.shape[1] == ids.shape[1] + 2



def test_one_step_pretraining_cpu(tmp_path):
    from novara.training.engine import train
    corpus = tmp_path / "corpus.txt"
    corpus.write_text("A sufficiently long sentence for tokenizer training.नमस्ते दुनिया।\n" * 20, encoding="utf-8")
    tokenizer_path = tmp_path / "tokenizer.json"
    train_tokenizer([corpus], tokenizer_path, vocab_size=512, min_frequency=1)
    tokenizer = NovaraTokenizer(tokenizer_path)
    train_bin, val_bin = tmp_path / "train.bin", tmp_path / "val.bin"
    sample = tokenizer.encode(corpus.read_text(encoding="utf-8"))
    np.asarray(sample * 3, dtype=np.uint32).tofile(train_bin)
    np.asarray(sample * 2, dtype=np.uint32).tofile(val_bin)
    cfg = tiny_config(tokenizer.vocab_size)
    result = train(cfg, str(train_bin), str(val_bin), str(tokenizer_path),
                   str(tmp_path / "run"), max_steps=1, batch_size=2,
                   grad_accum=1, eval_interval=1, eval_batches=1,
                   save_interval=1, warmup_steps=1, amp="none")
    assert result["steps"] == 1
    assert (tmp_path / "run" / "latest.pt").exists()
    assert (tmp_path / "run" / "best.pt").exists()
    resumed = train(cfg, str(train_bin), str(val_bin), str(tokenizer_path),
                    str(tmp_path / "run"), max_steps=2, batch_size=2,
                    grad_accum=1, eval_interval=1, eval_batches=1,
                    save_interval=1, warmup_steps=1, amp="none",
                    resume=str(tmp_path / "run" / "latest.pt"))
    assert resumed["steps"] == 2
    checkpoint = torch.load(tmp_path / "run" / "latest.pt", map_location="cpu", weights_only=False)
    assert checkpoint["step"] == 2
    assert checkpoint["scheduler_state_dict"] is not None