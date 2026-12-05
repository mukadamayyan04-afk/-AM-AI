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


def test_reasoning_evaluator_materializes_generators_and_rejects_empty():
    cases = [{"id": "a", "prompt": "p", "expected_contains": ["ok"]}]
    report = evaluate_responses(iter(cases), lambda _: "ok")
    assert report["total"] == 1
    assert report["case_ids"] == ["a"]
    with pytest.raises(ValueError, match="empty"):
        evaluate_responses(iter(()), lambda _: "anything")


def test_reasoning_comparison_checks_case_identity_and_report_integrity():
    cases = [
        {"id": "a", "prompt": "p1", "expected_contains": ["ok"], "category": "logic"},
        {"id": "b", "prompt": "p2", "expected_contains": ["yes"], "category": "logic"},
    ]
    baseline = evaluate_responses(cases, lambda _: "ok yes")
    candidate = evaluate_responses(cases, lambda _: "ok")
    altered = dict(candidate)
    altered["case_ids"] = ["b", "a"]
    with pytest.raises(ValueError, match="case identities"):
        compare_reports(baseline, altered)
    altered = dict(candidate)
    altered["passed"] = 2
    with pytest.raises(ValueError, match="counts"):
        compare_reports(baseline, altered)


def test_reasoning_report_write_is_atomic_and_rejects_nan(tmp_path):
    from novara.evaluation.tasks import write_report
    target = tmp_path / "nested" / "report.json"
    write_report({"score": 1}, target)
    assert target.exists()
    assert not list(target.parent.glob("*.tmp"))
    with pytest.raises(ValueError):
        write_report({"score": float("nan")}, target)