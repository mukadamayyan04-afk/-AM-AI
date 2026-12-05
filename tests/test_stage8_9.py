import json
import numpy as np
import pytest
import torch
from novara.config import NovaraConfig
from novara.model import NovaraModel
from novara.multimodal import MultimodalBridge, prepare_multimodal_inputs, validate_manifest, save_bridge, load_bridge
from novara.tokenizer import train_tokenizer, NovaraTokenizer
from novara.training.checkpoint import save_checkpoint
from novara.inference.runtime import NovaraRuntime
from novara.inference.export import export_bundle
from novara.inference.registry import ModelRegistry


def fixture(tmp_path):
    corpus=tmp_path/"corpus.txt"
    corpus.write_text(("NOVARA test text. नमस्ते दुनिया।\n")*12,encoding="utf-8")
    tokenizer_path=tmp_path/"tokenizer.json"
    train_tokenizer([corpus],tokenizer_path,vocab_size=512,min_frequency=1)
    tok=NovaraTokenizer(tokenizer_path)
    cfg=NovaraConfig(vocab_size=tok.vocab_size,max_seq_len=32,d_model=32,n_layers=1,n_heads=4,mlp_hidden_dim=64)
    model=NovaraModel(cfg); opt=torch.optim.AdamW(model.parameters(),lr=1e-3)
    checkpoint=tmp_path/"model.pt"; save_checkpoint(checkpoint,model,opt,None,0,cfg)
    return corpus,tokenizer_path,tok,cfg,checkpoint


def test_multimodal_bridge_and_model_embeddings(tmp_path):
    corpus,tokenizer_path,tok,cfg,checkpoint=fixture(tmp_path)
    model=NovaraModel(cfg)
    bridge=MultimodalBridge(d_model=cfg.d_model,vision_dim=16,audio_dim=20)
    ids=torch.tensor([tok.encode("describe this")],dtype=torch.long)
    vision=torch.randn(1,3,16); audio=torch.randn(1,4,20)
    embeds=prepare_multimodal_inputs(model,ids,bridge,vision,audio)
    assert embeds.shape==(1,3+4+ids.size(1),cfg.d_model)
    output=model(inputs_embeds=embeds)
    assert output.logits.shape[:2]==embeds.shape[:2]
    with pytest.raises(ValueError): model(input_ids=ids,inputs_embeds=embeds)


def test_multimodal_manifest_validation(tmp_path):
    (tmp_path/"pic.jpg").write_bytes(b"test")
    manifest=tmp_path/"manifest.jsonl"
    manifest.write_text(json.dumps({"modality":"image_text","image":"pic.jpg","text":"a picture"})+"\n",encoding="utf-8")
    assert validate_manifest(manifest)["valid"]
    manifest.write_text(json.dumps({"modality":"image_text","image":"../outside.jpg"})+"\n",encoding="utf-8")
    assert not validate_manifest(manifest)["valid"]


def test_native_runtime_export_registry_and_quantization(tmp_path):
    corpus,tokenizer_path,tok,cfg,checkpoint=fixture(tmp_path)
    runtime=NovaraRuntime(checkpoint,tokenizer_path,device="cpu")
    result=runtime.generate("hello",max_new_tokens=2,top_k=5)
    assert isinstance(result,str)
    chunks=list(runtime.stream("hello",max_new_tokens=2,top_k=5))
    assert len(chunks)<=2
    bundle=tmp_path/"bundle"
    manifest=export_bundle(checkpoint,tokenizer_path,bundle,version="test-1")
    assert manifest["sha256"]["model.pt"]
    registry=ModelRegistry(tmp_path/"registry.json")
    item=registry.register("AM NOVARA","test-1",bundle/"model.pt",bundle/"tokenizer.json",activate=True)
    assert registry.list()["active"]==item["id"]
    assert registry.activate(item["id"])==item["id"]
    quantized=NovaraRuntime(checkpoint,tokenizer_path,device="cpu",quantize=True)
    assert quantized.quantized