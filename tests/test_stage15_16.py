import json
import pytest
import torch
from novara.config import NovaraConfig
from novara.model import NovaraModel
from novara.multimodal import MultimodalBridge, prepare_multimodal_inputs, validate_manifest
from novara.tokenizer import NovaraTokenizer, train_tokenizer
from novara.training.sft_data import prepare_sft
from novara.training.sft import train_sft


def fixture(tmp_path):
    corpus = tmp_path / "corpus.txt"
    corpus.write_text(("NOVARA independent test. नमस्ते दुनिया। Hello there.\n") * 40, encoding="utf-8")
    tokenizer_path = tmp_path / "tokenizer.json"
    train_tokenizer([corpus], tokenizer_path, vocab_size=512, min_frequency=1)
    tok = NovaraTokenizer(tokenizer_path)
    cfg = NovaraConfig(vocab_size=tok.vocab_size, max_seq_len=64, d_model=32,
                       n_layers=1, n_heads=4, mlp_hidden_dim=64)
    return tokenizer_path, tok, cfg


def test_multiturn_sft_masks_user_and_assistant_marker(tmp_path):
    tokenizer_path, tok, cfg = fixture(tmp_path)
    source = tmp_path / "chat.jsonl"
    source.write_text(json.dumps({"messages": [
        {"role": "user", "content": "Hi"},
        {"role": "assistant", "content": "Hello"},
        {"role": "user", "content": "How are you?"},
        {"role": "assistant", "content": "I am well."}
    ]}) + "\n", encoding="utf-8")
    output = tmp_path / "sft.jsonl"
    manifest = prepare_sft(source, tokenizer_path, output, max_seq_len=64)
    row = json.loads(output.read_text(encoding="utf-8").splitlines()[0])
    supervised = [i for i, value in enumerate(row["labels"]) if value != -100]
    assert manifest["records_kept"] == 1
    assert len(supervised) > 0
    # Every supervised target is after an assistant marker; role marker itself is masked.
    assert row["labels"][supervised[0]] != tok.assistant_id
    assert manifest["assistant_supervised_tokens"] > 0


def test_stage15_sft_training_smoke(tmp_path):
    tokenizer_path, tok, cfg = fixture(tmp_path)
    source = tmp_path / "instructions.jsonl"
    source.write_text(json.dumps({"instruction": "Say hello", "output": "Hello there."}) + "\n", encoding="utf-8")
    prepared = tmp_path / "prepared.jsonl"
    prepare_sft(source, tokenizer_path, prepared, max_seq_len=64)
    result = train_sft(cfg, str(prepared), str(tokenizer_path), str(tmp_path / "run"),
                       max_steps=1, batch_size=1, save_interval=1, allow_random_init=True, allow_unreviewed_data=True)
    assert result["steps"] == 1
    assert (tmp_path / "run" / "latest-sft.pt").is_file()


def test_stage15_cuda_requirement_refuses_cpu(tmp_path):
    if not torch.cuda.is_available():
        tokenizer_path, tok, cfg = fixture(tmp_path)
        source = tmp_path / "sft.jsonl"
        source.write_text(json.dumps({"input_ids": [tok.bos_token_id, tok.assistant_id, tok.eos_token_id],
                                      "labels": [-100, tok.eos_token_id, tok.eos_token_id]}) + "\n")
        with pytest.raises(RuntimeError, match="CUDA"):
            train_sft(cfg, str(source), str(tokenizer_path), str(tmp_path / "run"),
                      max_steps=1, batch_size=1, require_cuda=True)


def test_video_adapter_projects_temporal_features_and_combines_modalities(tmp_path):
    cfg = NovaraConfig(vocab_size=128, max_seq_len=32, d_model=32,
                       n_layers=1, n_heads=4, mlp_hidden_dim=64)
    model = NovaraModel(cfg)
    bridge = MultimodalBridge(d_model=32, vision_dim=16, audio_dim=20,
                              video_dim=24, max_video_frames=8)
    ids = torch.randint(0, cfg.vocab_size, (2, 5))
    video = torch.randn(2, 4, 24)
    audio = torch.randn(2, 3, 20)
    embeds = prepare_multimodal_inputs(model, ids, bridge,
                                       audio_features=audio, video_features=video)
    assert embeds.shape == (2, 4 + 3 + 5, 32)
    assert model(inputs_embeds=embeds).logits.shape[:2] == embeds.shape[:2]
    with pytest.raises(ValueError, match="max_video_frames"):
        bridge(video_features=torch.randn(2, 9, 24))


def test_video_manifest_paths_and_modalities(tmp_path):
    (tmp_path / "clip.mp4").write_bytes(b"fixture")
    manifest = tmp_path / "manifest.jsonl"
    manifest.write_text(json.dumps({"modality": "video_text", "video": "clip.mp4",
                                    "text": "a short clip"}) + "\n", encoding="utf-8")
    assert validate_manifest(manifest)["valid"]
    manifest.write_text(json.dumps({"modality": "video_text", "video": "../escape.mp4"}) + "\n",
                        encoding="utf-8")
    assert not validate_manifest(manifest)["valid"]