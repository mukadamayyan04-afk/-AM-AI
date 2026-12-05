import pytest
from novara.agents import SafeToolRegistry, execute_plan, validate_plan
from novara.agents.tools import ToolCallError
from novara.evaluation.tasks import evaluate_responses
from novara.inference.security import SlidingWindowLimiter, bearer_token_matches, validate_server_security

def test_safe_tool_registry_and_calculator():
    registry = SafeToolRegistry()
    assert registry.call('calculator', {'expression': '(12 + 8) * 2'})['result'] == 40
    assert registry.call('text_stats', {'text': 'one two\nthree'})['words'] == 3
    with pytest.raises(ToolCallError): registry.call('python', {'code': 'print(1)'})
    with pytest.raises(ToolCallError): registry.call('calculator', {'expression': "__import__('os')"})

def test_bounded_plan_stops_on_disallowed_tool():
    plan = {'steps': [{'tool': 'calculator', 'arguments': {'expression': '7*6'}}, {'tool': 'shell', 'arguments': {'command': 'id'}}]}
    result = execute_plan(plan)
    assert result['ok'] is False and len(result['results']) == 2
    assert result['results'][0]['result']['result'] == 42
    with pytest.raises(ValueError): validate_plan({'steps': []})

def test_task_evaluation_is_deterministic():
    report = evaluate_responses([{'id': 'a', 'prompt': 'x', 'expected_contains': ['ok']}], lambda _: 'OK')
    assert report['passed'] == 1 and report['pass_rate'] == 1.0

def test_rate_limiter_and_bearer_auth():
    limiter = SlidingWindowLimiter(limit=2, window_seconds=10)
    assert limiter.allow('client', now=1)
    assert limiter.allow('client', now=2)
    assert not limiter.allow('client', now=3)
    assert limiter.allow('client', now=12)
    assert bearer_token_matches('Bearer secret', 'secret')
    assert not bearer_token_matches('Bearer wrong', 'secret')

def test_remote_server_refuses_no_auth():
    with pytest.raises(RuntimeError, match='NOVARA_API_KEY'):
        validate_server_security(host='0.0.0.0')
    assert validate_server_security(api_key='secret', host='0.0.0.0') == 'bearer_auth'