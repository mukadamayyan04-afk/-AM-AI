import pytest

from novara.evaluation.multilingual import evaluate_multilingual


def test_multilingual_report_contains_per_language_metrics():
    cases = [
        {"id": "en-1", "language": "en", "prompt": "English", "expected_contains": ["hello"]},
        {"id": "hi-1", "language": "hi", "prompt": "Hindi", "expected_contains": ["namaste"]},
        {"id": "hi-2", "language": "hi", "prompt": "Hindi two", "expected_contains": ["namaste"]},
    ]
    report = evaluate_multilingual(cases, lambda prompt: "hello" if prompt == "English" else "namaste")
    assert report["total"] == 3
    assert report["language_metrics"]["en"]["pass_rate"] == 1.0
    assert report["language_metrics"]["hi"]["pass_rate"] == 1.0
    assert report["benchmark_type"] == "caller-supplied-held-out-multilingual"


@pytest.mark.parametrize("case", [
    {"id": "x", "language": "", "prompt": "x", "expected_contains": ["x"]},
    {"id": "x", "language": "not a tag", "prompt": "x", "expected_contains": ["x"]},
    {"id": "x", "language": "en", "prompt": "", "expected_contains": ["x"]},
])
def test_multilingual_benchmark_rejects_invalid_cases(case):
    with pytest.raises(ValueError):
        evaluate_multilingual([case], lambda _: "x")


def test_multilingual_benchmark_rejects_duplicate_ids():
    base = {"language": "en", "prompt": "x", "expected_contains": ["x"]}
    with pytest.raises(ValueError, match="Duplicate"):
        evaluate_multilingual([{**base, "id": "same"}, {**base, "id": "same"}],
                              lambda _: "x")
