# tests/test_near_duplicate_review.py

import hashlib, json
import pytest
from novara.data.review_near_duplicates import apply_review


def test_hash_pinned_review_removes_only_adjudicated_record(tmp_path):
    keep = 'Keep this original sentence.'
    drop = '➡️ Keep this original sentence.'
    source = tmp_path / 'train.jsonl'
    source.write_text(''.join(json.dumps({'text': x}, ensure_ascii=False) + '\n' for x in [keep, drop]), encoding='utf-8')
    decisions = tmp_path / 'decisions.json'
    decisions.write_text(json.dumps({'decisions': [{'drop_sha256': hashlib.sha256(drop.encode()).hexdigest(), 'reason': 'decorative duplicate'}]}), encoding='utf-8')
    output = tmp_path / 'reviewed.jsonl'
    result = apply_review(source, decisions, output)
    assert result['removed_count'] == 1
    assert [json.loads(x)['text'] for x in output.read_text(encoding='utf-8').splitlines()] == [keep]


def test_review_fails_closed_when_hash_is_not_found(tmp_path):
    source = tmp_path / 'train.jsonl'
    source.write_text(json.dumps({'text': 'Some source text.'}) + '\n', encoding='utf-8')
    decisions = tmp_path / 'decisions.json'
    decisions.write_text(json.dumps({'decisions': [{'drop_sha256': '0' * 64, 'reason': 'review'}]}), encoding='utf-8')
    output = tmp_path / 'reviewed.jsonl'
    with pytest.raises(ValueError, match='not found'):
        apply_review(source, decisions, output)
    assert not output.exists()