import pytest
from novara.evaluation.tasks import evaluate_responses, compare_reports, load_cases


def test_reasoning_evaluator_rejects_vacuous_and_duplicate_cases():
    with pytest.raises(ValueError, match="at least one"):
        evaluate_responses([{"id": "x", "prompt": "prompt"}], lambda _: "anything")
    cases = [
        {"id": "x", "prompt": "prompt", "expected_contains": ["ok"]},
        {"id": "x", "prompt": "another", "forbidden_contains": ["bad"]},
    ]
    with pytest.raises(ValueError, match="Duplicate"):
        evaluate_responses(cases, lambda _: "ok")


def test_reasoning_evaluator_fails_closed_for_empty_and_non_string_outputs():
    cases = [{"id": "a", "prompt": "prompt", "expected_contains": ["ok"]}]
    assert evaluate_responses(cases, lambda _: "")["failed"] == 1
    assert evaluate_responses(cases, lambda _: None)["failed"] == 1


def test_reasoning_comparison_requires_same_benchmark():
    a = evaluate_responses([{"id": "a", "prompt": "p", "expected_contains": ["ok"]}], lambda _: "ok")
    b = evaluate_responses([{"id": "a", "prompt": "p", "expected_contains": ["ok"]}], lambda _: "no")
    assert compare_reports(a, b)["pass_rate_delta"] == -1.0
    other = evaluate_responses([{"id": "b", "prompt": "p", "expected_contains": ["ok"]}], lambda _: "ok")
    with pytest.raises(ValueError, match="different benchmark"):
        compare_reports(a, other)


def test_reasoning_case_loader_rejects_duplicate_ids(tmp_path):
    path = tmp_path / "cases.jsonl"
    path.write_text('{"id":"a","prompt":"p","expected_contains":["ok"]}\n'
                    '{"id":"a","prompt":"q","expected_contains":["yes"]}\n', encoding="utf-8")
    with pytest.raises(ValueError, match="Duplicate"):
        load_cases(path)