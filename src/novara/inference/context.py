"""Token-budgeted conversation assembly for NOVARA inference."""
from __future__ import annotations

from typing import Iterable

_ALLOWED_ROLES = {"system", "user", "assistant", "tool"}


def _render(message: dict) -> str:
    role = message["role"]
    content = message["content"]
    return f"[{role.upper()}]\n{content}\n"


def assemble_context(
    messages: Iterable[dict],
    tokenizer,
    *,
    max_context_tokens: int,
    reserve_new_tokens: int = 0,
) -> dict:
    """Build a bounded prompt, preserving system guidance and the newest turn.

    Oldest non-system messages are dropped first. If the newest message alone
    exceeds the available budget, its left side is truncated at token boundaries.
    This is deterministic and deliberately does not claim persistent memory.
    """
    if not isinstance(max_context_tokens, int) or isinstance(max_context_tokens, bool) or max_context_tokens < 1:
        raise ValueError("max_context_tokens must be a positive integer")
    if not isinstance(reserve_new_tokens, int) or isinstance(reserve_new_tokens, bool):
        raise ValueError("reserve_new_tokens must be an integer")
    if reserve_new_tokens < 0 or reserve_new_tokens >= max_context_tokens:
        raise ValueError("reserve_new_tokens must be non-negative and smaller than context budget")

    items = list(messages)
    if not items:
        raise ValueError("At least one conversation message is required")
    clean = []
    for index, item in enumerate(items):
        if not isinstance(item, dict) or set(item) != {"role", "content"}:
            raise ValueError(f"Message {index} must contain exactly role and content")
        role, content = item["role"], item["content"]
        if role not in _ALLOWED_ROLES:
            raise ValueError(f"Unsupported message role at index {index}")
        if not isinstance(content, str) or not content.strip():
            raise ValueError(f"Message {index} content must be a non-empty string")
        clean.append({"role": role, "content": content})

    budget = max_context_tokens - reserve_new_tokens
    systems = [item for item in clean if item["role"] == "system"]
    conversation = [item for item in clean if item["role"] != "system"]
    if not conversation:
        raise ValueError("At least one non-system conversation message is required")

    def encode(items_to_encode):
        prompt = "".join(_render(item) for item in items_to_encode)
        return prompt, tokenizer.encode(prompt)

    selected = systems + conversation
    prompt, ids = encode(selected)
    dropped = 0
    while len(ids) > budget and len(conversation) > 1:
        conversation.pop(0)
        dropped += 1
        selected = systems + conversation
        prompt, ids = encode(selected)

    if len(ids) > budget:
        # System guidance is never silently truncated. If it alone consumes the
        # budget, fail closed rather than removing safety or instruction context.
        system_prompt, system_ids = encode(systems) if systems else ("", [])
        latest = conversation[-1]
        latest_prompt, latest_ids = encode([latest])
        remaining = budget - len(system_ids)
        if remaining <= 0:
            raise ValueError("System messages leave no room for the latest conversation message")
        if len(latest_ids) > remaining:
            header = tokenizer.encode(f"[{latest['role'].upper()}]\n")
            suffix = tokenizer.encode("\n")
            content_ids = tokenizer.encode(latest["content"])
            room = remaining - len(header) - len(suffix)
            if room < 1:
                raise ValueError("Context budget is too small for a message")
            latest = dict(latest)
            latest["content"] = tokenizer.decode(content_ids[-room:])
            conversation[-1] = latest
            selected = systems + [latest]
            prompt, ids = encode(selected)
        else:
            selected = systems + [latest]
            prompt, ids = encode(selected)

    if len(ids) > budget:
        raise ValueError("Unable to fit conversation into the requested context budget")
    return {
        "prompt": prompt,
        "token_count": len(ids),
        "context_budget": budget,
        "dropped_messages": dropped,
        "truncated_latest_message": selected[-1]["content"] != clean[-1]["content"],
        "included_messages": len(selected),
    }
