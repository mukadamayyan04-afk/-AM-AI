# tests/test_dataset_audit.py

import json, hashlib
from pathlib import Path
import pytest
from novara.data.audit import audit_splits
from novara.data.prepare import prepare_dataset

def row(text,group,language='en'):
 return {'text':text,'language':language,'source_id':'test-source','license':'CC0-1.0','sha256':hashlib.sha256(text.encode()).hexdigest(),'group_sha256':group}
def write_rows(path,rows): path.write_text(''.join(json.dumps(x,ensure_ascii=False)+'\n' for x in rows),encoding='utf-8')
def test_audit_passes_clean_disjoint_group_splits(tmp_path):
 train,val=tmp_path/'train.jsonl',tmp_path/'val.jsonl'; write_rows(train,[row('This is a sufficiently long training sentence.','a')]); write_rows(val,[row('This is another sufficiently long validation sentence.','b')]); result=audit_splits(train,val)
 assert result['passed'] and result['cross_split_exact_duplicate_count']==0 and result['cross_split_group_leakage_count']==0 and len(result['files']['train']['sha256'])==64
def test_audit_fails_exact_duplicate_and_group_leakage(tmp_path):
 train,val=tmp_path/'train.jsonl',tmp_path/'val.jsonl'; text='This duplicated sentence is long enough to be audited.'; write_rows(train,[row(text,'same')]); write_rows(val,[row(text,'same')]); result=audit_splits(train,val)
 assert not result['passed'] and result['cross_split_exact_duplicate_count']==1 and result['cross_split_group_leakage_count']==1

def test_audit_fails_exact_duplicates_within_one_split(tmp_path):
 train,val=tmp_path/'train.jsonl',tmp_path/'val.jsonl'
 repeated='This exact sentence is duplicated inside the training split.'
 write_rows(train,[row(repeated,'train-group'),row(repeated,'train-group')])
 write_rows(val,[row('A different sufficiently long validation sentence.','validation-group')])
 result=audit_splits(train,val,near_duplicate_sample_limit=0)
 assert not result['passed']
 assert result['counts']['train_within_split_duplicates']==1

def test_full_near_duplicate_scan_fingerprints_both_splits(tmp_path):
 train,val=tmp_path/'train.jsonl',tmp_path/'val.jsonl'
 text='A sufficiently long sentence repeated across the training and validation split.'
 write_rows(train,[row(text,'train-group')])
 write_rows(val,[row(text,'validation-group')])
 result=audit_splits(train,val,near_duplicate_sample_limit=0)
 assert result['near_duplicate_sample_limit']==0
 assert result['near_duplicate_records_sampled']==2
 assert result['near_duplicate_candidate_count_capped']>=1
 assert {item['split_a'] for item in result['near_duplicate_candidates']}=={'train'}


def test_audit_rejects_negative_near_duplicate_sample_limit(tmp_path):
 train,val=tmp_path/'train.jsonl',tmp_path/'val.jsonl'
 write_rows(train,[])
 write_rows(val,[])
 with pytest.raises(ValueError,match='must be zero'):
  audit_splits(train,val,near_duplicate_sample_limit=-1)


def test_audit_rejects_malformed_jsonl(tmp_path):
 train,val=tmp_path/'train.jsonl',tmp_path/'val.jsonl'; train.write_text('{bad json}\n'); val.write_text('')
 with pytest.raises(ValueError,match='Malformed JSONL'): audit_splits(train,val)
def test_prepare_manifest_contains_input_and_output_hashes(tmp_path):
 source=tmp_path/'source.jsonl'; source.write_text(json.dumps({'text':'A sufficiently long clean sentence for NOVARA.'})+'\n'); manifest=prepare_dataset(source,tmp_path/'out',min_chars=10,validation_percent=0)
 assert manifest['schema_version']==3 and len(manifest['source_sha256'])==64 and len(manifest['outputs']['train']['sha256'])==64 and len(manifest['outputs']['validation']['sha256'])==64

def test_prepare_filters_separator_only_noise(tmp_path):
    source=tmp_path/'noise.jsonl'
    source.write_text(json.dumps({'text':'-'*200})+'\n'+json.dumps({'text':'A genuinely meaningful sentence with enough letters.'})+'\n',encoding='utf-8')
    manifest=prepare_dataset(source,tmp_path/'cleaned',min_chars=10,validation_percent=0)
    assert manifest['counts']['low_quality']==1
    rows=[json.loads(line) for line in (tmp_path/'cleaned'/'train.jsonl').read_text().splitlines() if line]
    assert len(rows)==1 and rows[0]['text'].startswith('A genuinely')