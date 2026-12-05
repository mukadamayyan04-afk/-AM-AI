import json
import numpy as np
import torch
from novara.config import NovaraConfig
from novara.model import NovaraModel
from novara.tokenizer import train_tokenizer, NovaraTokenizer
from novara.training.checkpoint import save_checkpoint
from novara.training.sft_data import prepare_sft
from novara.training.sft import SFTDataset, train_sft
from novara.training.evaluate import evaluate_checkpoint

def make_fixture(tmp_path):
    corpus=tmp_path/"corpus.txt"
    corpus.write_text(("A small independent NOVARA test corpus. नमस्ते दुनिया।\n")*30,encoding="utf-8")
    tokenizer_path=tmp_path/"tokenizer.json"
    train_tokenizer([corpus],tokenizer_path,vocab_size=512,min_frequency=1)
    tok=NovaraTokenizer(tokenizer_path)
    cfg=NovaraConfig(vocab_size=tok.vocab_size,max_seq_len=16,d_model=32,n_layers=1,n_heads=4,mlp_hidden_dim=64)
    return corpus,tokenizer_path,tok,cfg

def test_sft_formatter_masks_prompt_and_trains(tmp_path):
    corpus,tokenizer_path,tok,cfg=make_fixture(tmp_path)
    source=tmp_path/"instructions.jsonl"
    source.write_text(json.dumps({"instruction":"Hi","output":"OK"})+"\n",encoding="utf-8")
    prepared=tmp_path/"sft.jsonl"
    manifest=prepare_sft(source,tokenizer_path,prepared,max_seq_len=16)
    assert manifest["records_kept"]==1
    row=json.loads(prepared.read_text(encoding="utf-8").splitlines()[0])
    first_supervised=next(i for i,v in enumerate(row["labels"]) if v!=-100)
    assert first_supervised>0
    assert row["labels"][first_supervised]==tok.encode("OK")[0]
    dataset=SFTDataset(prepared,16)
    x,y=dataset.batch([0],tok.pad_token_id,torch.device("cpu"),16)
    assert x.shape==y.shape==(1,16)
    assert (y!=-100).any()
    result=train_sft(cfg,str(prepared),str(tokenizer_path),str(tmp_path/"sft-run"),max_steps=1,batch_size=1,save_interval=1, allow_random_init=True, allow_unreviewed_data=True)
    assert result["steps"]==1
    assert (tmp_path/"sft-run"/"latest-sft.pt").exists()

def test_stage6_evaluation_report(tmp_path):
    corpus,tokenizer_path,tok,cfg=make_fixture(tmp_path)
    model=NovaraModel(cfg)
    opt=torch.optim.AdamW(model.parameters(),lr=1e-3)
    checkpoint=tmp_path/"base.pt"
    save_checkpoint(checkpoint,model,opt,None,0,cfg)
    ids=np.asarray(tok.encode(corpus.read_text(encoding="utf-8")),dtype=np.uint32)
    eval_bin=tmp_path/"eval.bin"; np.tile(ids,4).tofile(eval_bin)
    report=evaluate_checkpoint(str(checkpoint),str(tokenizer_path),str(eval_bin),batch_size=1,batches=1,profile_steps=1,max_new_tokens=2)
    assert report["eval_loss"]>0
    assert report["perplexity"]>1
    assert report["generation_tokens_per_second"]>0