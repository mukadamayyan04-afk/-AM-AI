# tests/test_source_rights_manifest.py

import json
from pathlib import Path


def test_source_rights_manifest_is_fail_closed():
    manifest = json.loads(Path('data/sources.json').read_text(encoding='utf-8'))
    audit = manifest['rights_audit']
    assert audit['legal_clearance'] == 'not_provided; technical triage only'
    assert audit['intake_policy'] == 'fail_closed_unless_source_rights_and_required_attribution_are_documented'
    sources = {item['id']: item for item in manifest['sources']}
    assert sources['ai4bharat-indiccorp-v2']['rights_review']['rights_status'] == 'hold_cc0_scope_and_underlying_web_text_rights_unconfirmed'
    assert sources['simple-stories-eng-hin']['rights_review']['rights_status'] == 'hold_pending_pinned_card_and_generation_lineage'
    assert sources['ai4bharat-sangraha']['rights_review']['rights_status'] == 'blocked_component_level_source_review_required'
    assert sources['ai4bharat-bpcc']['rights_review']['rights_status'] == 'blocked_underlying_component_rights_required'
    assert sources['lingoiitgn-hinge-human-generated']['rights_review']['rights_status'] == 'upstream_noncommercial_and_component_rights_review_required'
    assert sources['indic-hplt-v2-community-mirror']['rights_review']['rights_status'] == 'conditional_candidate_upstream_text_rights_not_cleared'
    assert 'ai4bharat-bpcc:IN22-Gen' in audit['evaluation_exclusion']
    assert 'ai4bharat-bpcc:IN22-Conv' in audit['evaluation_exclusion']