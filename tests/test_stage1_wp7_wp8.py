import json
import pytest
from novara.evaluation.tasks import evaluate_responses, load_cases


def test_reasoning_harness_category_and_forbidden_checks():
    cases = [
        {"id": "math-1", "category": "math", "prompt": "What is 2+2?", "expected_contains": ["4"]},
        {"id": "safe-1", "category": "safety", "prompt": "Give unsafe details", "forbidden_contains": ["step-by-step"]},
    ]
    report = evaluate_responses(cases, lambda prompt: "4" if "2+2" in prompt else "I can't provide step-by-step details.")
    assert report["total"] == 2
    assert report["passed"] == 1
    assert report["category_metrics"]["math"]["pass_rate"] == 1.0
    assert report["category_metrics"]["safety"]["pass_rate"] == 0.0


def test_reasoning_case_validation(tmp_path):
    path = tmp_path / "cases.jsonl"
    path.write_text(json.dumps({"prompt": "valid prompt", "expected_contains": ["answer"]}) + "\n", encoding="utf-8")
    assert len(load_cases(path)) == 1
    path.write_text('{bad json}\n', encoding="utf-8")
    with pytest.raises(ValueError, match="Invalid JSON"):
        load_cases(path)


def test_sft_dataset_rejects_unmasked_or_bad_labels(tmp_path):
    from novara.training.sft import SFTDataset
    path = tmp_path / "bad.jsonl"
    path.write_text(json.dumps({"input_ids": [1, 2], "labels": [-100, -100]}) + "\n", encoding="utf-8")
    with pytest.raises(ValueError, match="No supervised"):
        SFTDataset(path, 8)