"""Validated, bounded task plans; plans are data, never executable code."""
from .tools import SafeToolRegistry, ToolCallError

MAX_STEPS = 8

def validate_plan(plan):
    if not isinstance(plan, dict) or set(plan) != {"steps"} or not isinstance(plan["steps"], list):
        raise ValueError("Plan must be an object containing only a steps array")
    if not 1 <= len(plan["steps"]) <= MAX_STEPS:
        raise ValueError(f"Plan must contain 1 to {MAX_STEPS} steps")
    clean = []
    for index, step in enumerate(plan["steps"]):
        if not isinstance(step, dict) or set(step) != {"tool", "arguments"}:
            raise ValueError(f"Step {index} must contain only tool and arguments")
        if not isinstance(step["tool"], str) or not isinstance(step["arguments"], dict):
            raise ValueError(f"Step {index} has invalid types")
        clean.append({"tool": step["tool"], "arguments": step["arguments"]})
    return clean

def execute_plan(plan, registry=None):
    registry = registry or SafeToolRegistry()
    steps = validate_plan(plan)
    results = []
    for index, step in enumerate(steps):
        try:
            result = registry.call(step["tool"], step["arguments"])
        except ToolCallError as exc:
            results.append({"step": index, "ok": False, "error": str(exc)})
            break
        results.append({"step": index, "ok": True, "tool": step["tool"], "result": result})
    return {"ok": all(item["ok"] for item in results), "results": results}