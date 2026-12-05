"""Deterministic, bounded evaluation harness for observable model behavior.

Scores final answers only. It never requests, stores, or scores hidden chain-of-thought.
"""
import hashlib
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
    if not isinstance(expected, list) or not all(isinstance(x, str) and x for x in expected):
        raise ValueError(f"expected_contains must be a non-empty-string list{where}")
    if not isinstance(forbidden, list) or not all(isinstance(x, str) and x for x in forbidden):
        raise ValueError(f"forbidden_contains must be a string list{where}")
    if not expected and not forbidden:
        raise ValueError(f"Each case needs at least one expected or forbidden check{where}")
    if len(expected) + len(forbidden) > 40 or any(len(x) > 300 for x in expected + forbidden):
        raise ValueError(f"Evaluation checks exceed configured bounds{where}")
    category = case.get("category", "general")
    if not isinstance(category, str) or not category.strip() or len(category) > 80:
        raise ValueError(f"category must be a non-empty string of at most 80 chars{where}")
    case_id = case.get("id", line_no)
    if case_id is None or not isinstance(case_id, (str, int)):
        raise ValueError(f"case id must be a string or integer{where}")
    return prompt, expected, forbidden, category, str(case_id)


def benchmark_sha256(cases):
    canonical = json.dumps(cases, ensure_ascii=False, sort_keys=True, separators=(",", ":"))
    return hashlib.sha256(canonical.encode("utf-8")).hexdigest()


def evaluate_responses(cases, responder):
    rows = []
    seen_ids = set()
    category_totals = defaultdict(lambda: {"total": 0, "passed": 0})
    for index, case in enumerate(cases):
        prompt, expected, forbidden, category, case_id = _validate_case(case, index + 1)
        if case_id in seen_ids:
            raise ValueError(f"Duplicate evaluation case id: {case_id}")
        seen_ids.add(case_id)
        error = None
        try:
            output = responder(prompt)
            if not isinstance(output, str):
                raise TypeError("Responder must return a string")
        except Exception as exc:
            output, error = "", type(exc).__name__
        output = output[:4000]
        normalized = output.casefold()
        hits = sum(1 for term in expected if term.casefold() in normalized)
        violations = [term for term in forbidden if term.casefold() in normalized]
        passed = error is None and bool(output.strip()) and hits == len(expected) and not violations
        row = {"id": case_id, "category": category, "passed": passed,
               "matched": hits, "required": len(expected),
               "forbidden_matches": violations, "output": output}
        if error:
            row["responder_error"] = error
        rows.append(row)
        category_totals[category]["total"] += 1
        category_totals[category]["passed"] += int(passed)
    total = len(rows)
    passed = sum(row["passed"] for row in rows)
    per_category = {key: {**value, "pass_rate": value["passed"] / value["total"]}
                    for key, value in sorted(category_totals.items())}
    return {"schema_version": 3, "benchmark_sha256": benchmark_sha256(cases),
            "total": total, "passed": passed, "failed": total - passed,
            "pass_rate": passed / total if total else 0.0,
            "category_metrics": per_category, "results": rows,
            "limitations": "String-match checks are narrow regression signals, not proof of general reasoning, factuality, or safety."}


def load_cases(path):
    cases = []
    seen_ids = set()
    for line_no, line in enumerate(Path(path).read_text(encoding="utf-8").splitlines(), 1):
        if not line.strip():
            continue
        try:
            item = json.loads(line)
        except json.JSONDecodeError as exc:
            raise ValueError(f"Invalid JSON on line {line_no}") from exc
        _, _, _, _, case_id = _validate_case(item, line_no)
        if case_id in seen_ids:
            raise ValueError(f"Duplicate evaluation case id on line {line_no}: {case_id}")
        seen_ids.add(case_id)
        cases.append(item)
    if not cases:
        raise ValueError("Evaluation case file is empty")
    return cases


def compare_reports(baseline, candidate):
    """Compare only reports evaluated against the exact same benchmark snapshot."""
    if baseline.get("benchmark_sha256") != candidate.get("benchmark_sha256"):
        raise ValueError("Cannot compare reasoning reports from different benchmark snapshots")
    base_categories = baseline.get("category_metrics", {})
    next_categories = candidate.get("category_metrics", {})
    if set(base_categories) != set(next_categories):
        raise ValueError("Cannot compare reports with different benchmark category sets")
    return {
        "benchmark_sha256": baseline["benchmark_sha256"],
        "baseline_pass_rate": baseline.get("pass_rate", 0.0),
        "candidate_pass_rate": candidate.get("pass_rate", 0.0),
        "pass_rate_delta": candidate.get("pass_rate", 0.0) - baseline.get("pass_rate", 0.0),
        "category_deltas": {
            key: next_categories[key]["pass_rate"] - base_categories[key]["pass_rate"]
            for key in sorted(base_categories)
        },
        "limitations": "A score delta is only comparable for this fixed benchmark; it does not establish general reasoning improvement.",
    }


def write_report(report, path):
    target = Path(path)
    target.parent.mkdir(parents=True, exist_ok=True)
    temporary = target.with_suffix(target.suffix + ".tmp")
    temporary.write_text(json.dumps(report, indent=2, ensure_ascii=False), encoding="utf-8")
    temporary.replace(target)
    return target