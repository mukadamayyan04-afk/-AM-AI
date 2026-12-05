"""Deterministic, bounded evaluation harness for reasoning-style tasks.

This scores observable final answers and concise user-facing explanations. It does
not request, store, or score private chain-of-thought traces.
"""
import json
from collections import defaultdict
from pathlib import Path


def _validate_case(case, line_no=None):
    where = f" on line {line_no}" if line_no else ""
    if not isinstance(case, dict):
        raise ValueError(f"Evaluation case must be an object{where}")
    prompt = case.get("prompt")
    expected = case.get("expected_contains", [])
    forbidden = case.get("forbidden_contains", [])
    if not isinstance(prompt, str) or not prompt.strip() or len(prompt) > 12000:
        raise ValueError(f"Each case needs a non-empty prompt of at most 12000 chars{where}")
    if not isinstance(expected, list) or not all(isinstance(x, str) for x in expected):
        raise ValueError(f"expected_contains must be a string list{where}")
    if not isinstance(forbidden, list) or not all(isinstance(x, str) for x in forbidden):
        raise ValueError(f"forbidden_contains must be a string list{where}")
    category = case.get("category", "general")
    if not isinstance(category, str) or not category.strip():
        raise ValueError(f"category must be a non-empty string{where}")
    return prompt, expected, forbidden, category


def evaluate_responses(cases, responder):
    rows = []
    category_totals = defaultdict(lambda: {"total": 0, "passed": 0})
    for index, case in enumerate(cases):
        prompt, expected, forbidden, category = _validate_case(case, index + 1)
        output = str(responder(prompt))
        normalized = output.casefold()
        hits = sum(1 for term in expected if term.casefold() in normalized)
        violations = [term for term in forbidden if term.casefold() in normalized]
        passed = hits == len(expected) and not violations
        row = {"id": case.get("id", index), "category": category,
               "passed": passed, "matched": hits, "required": len(expected),
               "forbidden_matches": violations, "output": output[:4000]}
        rows.append(row)
        category_totals[category]["total"] += 1
        category_totals[category]["passed"] += int(passed)
    total = len(rows)
    passed = sum(row["passed"] for row in rows)
    per_category = {key: {**value, "pass_rate": value["passed"] / value["total"]}
                    for key, value in sorted(category_totals.items())}
    return {"schema_version": 2, "total": total, "passed": passed,
            "failed": total - passed, "pass_rate": passed / total if total else 0.0,
            "category_metrics": per_category, "results": rows,
            "limitations": "String-match task checks are narrow regression signals, not proof of reasoning ability or safety."}


def load_cases(path):
    cases = []
    for line_no, line in enumerate(Path(path).read_text(encoding="utf-8").splitlines(), 1):
        if not line.strip():
            continue
        try:
            item = json.loads(line)
        except json.JSONDecodeError as exc:
            raise ValueError(f"Invalid JSON on line {line_no}") from exc
        _validate_case(item, line_no)
        cases.append(item)
    if not cases:
        raise ValueError("Evaluation case file is empty")
    return cases


def write_report(report, path):
    target = Path(path)
    target.parent.mkdir(parents=True, exist_ok=True)
    target.write_text(json.dumps(report, indent=2, ensure_ascii=False), encoding="utf-8")
    return target