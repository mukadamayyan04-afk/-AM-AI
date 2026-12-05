from pathlib import Path
import pytest
from novara.evaluation.checkpoint import evaluate_runtime


class FakeTokenizer:
    def metadata(self):
        return {"format": "fixture", "sha256": "fixture-tokenizer"}

    def decode(self, ids):
        return "".join(chr(value) for value in ids)


class FakeRuntime:
    def __init__(self):
        self.tokenizer = FakeTokenizer()
        self.device = "cpu"

    def prompt_ids(self, prompt):
        return [ord(char) for char in prompt]

    def generate_ids(self, prompt, **kwargs):
        return self.prompt_ids(prompt) + [ord(char) for char in "42"]


def test_checkpoint_evaluator_scores_only_generated_continuation(tmp_path):
    checkpoint = tmp_path / "model.pt"
    checkpoint.write_bytes(b"fixture checkpoint")
    cases = [{"id": "answer", "prompt": "What is the answer?", "expected_contains": ["42"]}]
    report = evaluate_runtime(FakeRuntime(), cases, checkpoint)
    assert report["passed"] == 1
    assert report["results"][0]["output"] == "42"
    assert report["model_run"]["checkpoint_sha256"]


def test_checkpoint_evaluator_bounds_generation_settings(tmp_path):
    checkpoint = tmp_path / "model.pt"
    checkpoint.write_bytes(b"fixture")
    with pytest.raises(ValueError, match="max_new_tokens"):
        evaluate_runtime(FakeRuntime(), [{"id": "a", "prompt": "p", "expected_contains": ["x"]}],
                         checkpoint, max_new_tokens=0)