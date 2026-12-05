import pytest
from novara.inference.code_support import coding_prompt

def test_coding_prompt_labels_context_untrusted():
    prompt = coding_prompt("Write a parser", "python", "user supplied code", ["No dependencies"])
    assert "LANGUAGE: python" in prompt
    assert "untrusted" in prompt.lower()
    assert "Do not execute supplied code" in prompt

def test_coding_prompt_rejects_unknown_language():
    with pytest.raises(ValueError):
        coding_prompt("Task", "made-up-language")

def test_coding_prompt_rejects_oversized_task():
    with pytest.raises(ValueError):
        coding_prompt("x" * 8001)
