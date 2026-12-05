import pytest

from novara.inference.context import assemble_context


class TinyTokenizer:
    def encode(self, text):
        return list(text.encode("utf-8"))

    def decode(self, ids):
        return bytes(ids).decode("utf-8", errors="ignore")


def test_context_keeps_system_and_latest_turn():
    tok = TinyTokenizer()
    result = assemble_context(
        [{"role": "system", "content": "Be accurate"},
         {"role": "user", "content": "old question"},
         {"role": "assistant", "content": "old answer"},
         {"role": "user", "content": "latest question"}],
        tok, max_context_tokens=100, reserve_new_tokens=10,
    )
    assert "[SYSTEM]" in result["prompt"]
    assert "latest question" in result["prompt"]
    assert result["token_count"] <= 90


def test_context_drops_oldest_messages_first():
    tok = TinyTokenizer()
    result = assemble_context(
        [{"role": "system", "content": "S"},
         {"role": "user", "content": "a" * 30},
         {"role": "assistant", "content": "b" * 30},
         {"role": "user", "content": "latest"}],
        tok, max_context_tokens=65,
    )
    assert "latest" in result["prompt"]
    assert result["dropped_messages"] >= 1


def test_oversized_latest_message_is_truncated_from_left():
    tok = TinyTokenizer()
    result = assemble_context(
        [{"role": "system", "content": "S"},
         {"role": "user", "content": "x" * 200}],
        tok, max_context_tokens=40,
    )
    assert result["truncated_latest_message"] is True
    assert result["token_count"] <= 40


def test_system_message_is_not_silently_truncated():
    with pytest.raises(ValueError, match="System messages leave no room"):
        assemble_context(
            [{"role": "system", "content": "s" * 100},
             {"role": "user", "content": "hello"}],
            TinyTokenizer(), max_context_tokens=20,
        )


@pytest.mark.parametrize("messages", [
    [],
    [{"role": "unknown", "content": "x"}],
    [{"role": "user", "content": ""}],
    [{"role": "user", "content": "x", "extra": True}],
])
def test_invalid_messages_rejected(messages):
    with pytest.raises(ValueError):
        assemble_context(messages, TinyTokenizer(), max_context_tokens=100)


def test_invalid_budgets_rejected():
    with pytest.raises(ValueError):
        assemble_context([{"role": "user", "content": "x"}], TinyTokenizer(), max_context_tokens=10, reserve_new_tokens=10)
