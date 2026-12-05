import json

from novara.data import hf_rows
from novara.data.prepare import prepare_dataset


def test_fetch_rows_persists_revision_config_and_language_split(tmp_path, monkeypatch):
    calls = []

    def fake_get_json(url):
        calls.append(url)
        if url.endswith('/ai4bharat/sangraha'):
            return {'sha': 'abc123'}
        if 'offset=0' in url:
            return {'rows': [{'row': {'text': 'This is a sufficiently long Hindi training sentence.', 'doc_id': '1'}},
                             {'row': {'text': 'Another sufficiently long Hindi training sentence.', 'doc_id': '2'}}]}
        return {'rows': [{'row': {'text': 'A third sufficiently long Hindi training sentence.', 'doc_id': '3'}}]}

    monkeypatch.setattr(hf_rows, '_get_json', fake_get_json)
    raw = tmp_path / 'raw.jsonl'
    result = hf_rows.fetch_rows('ai4bharat/sangraha', 'verified', 'hin', raw,
                                limit=3, page_size=2, license_label='CC-BY-4.0',
                                source_id='ai4bharat-sangraha')
    assert result['rows_written'] == 3
    assert result['revision_head_stable'] is True
    rows = [json.loads(line) for line in raw.read_text(encoding='utf-8').splitlines()]
    assert all(row['revision'] == 'abc123' for row in rows)
    assert all(row['config'] == 'verified' and row['split'] == 'hin' for row in rows)

    prepared = prepare_dataset(raw, tmp_path / 'prepared', text_columns=['text'],
                               lang_column='_intake_split', source_id='ai4bharat-sangraha',
                               license_name='CC-BY-4.0', validation_percent=0)
    assert prepared['dataset_revisions'] == ['abc123']
    assert prepared['dataset_configs'] == ['verified']
    assert prepared['dataset_splits'] == ['hin']
    train_rows = [json.loads(line) for line in (tmp_path / 'prepared/train.jsonl').read_text(encoding='utf-8').splitlines()]
    assert len(train_rows) == 3
    assert {row['language'] for row in train_rows} == {'hin'}


def test_fetch_rows_aborts_if_dataset_head_moves(tmp_path, monkeypatch):
    metadata_calls = {'count': 0}

    def fake_get_json(url):
        if url.endswith('/ai4bharat/sangraha'):
            metadata_calls['count'] += 1
            return {'sha': 'rev-a' if metadata_calls['count'] == 1 else 'rev-b'}
        return {'rows': [{'row': {'text': 'A sufficiently long record for the dataset sample.'}}]}

    monkeypatch.setattr(hf_rows, '_get_json', fake_get_json)
    output = tmp_path / 'should-not-exist.jsonl'
    import pytest
    with pytest.raises(RuntimeError, match='Dataset head changed during intake'):
        hf_rows.fetch_rows('ai4bharat/sangraha', 'verified', 'hin', output,
                           limit=1, page_size=1, license_label='CC-BY-4.0',
                           source_id='ai4bharat-sangraha')
    assert not output.exists()