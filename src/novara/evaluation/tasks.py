"""Deterministic, bounded evaluation harness for observable model behavior.

Scores final answers only. It never requests, stores, or scores hidden chain-of-thought.
"""
import hashlib
import json
import math
import os
import tempfile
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
    if not isinstance(expected, list) or not all(isinstance(x, str) and x.strip() for x in expected):
        raise ValueError(f"expected_contains must be a non-empty-string list{where}")
    if not isinstance(forbidden, list) or not all(isinstance(x, str) and x.strip() for x in forbidden):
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
    # Materialize once so generators are hashed and evaluated identically.
    cases = list(cases)
    if not cases:
        raise ValueError("Evaluation benchmark is empty")
    if len(cases) > 10000:
        raise ValueError("Evaluation benchmark exceeds the 10000-case safety limit")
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
            "case_ids": [row["id"] for row in rows],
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
        if len(cases) > 10000:
            raise ValueError("Evaluation benchmark exceeds the 10000-case safety limit")
    if not cases:
        raise ValueError("Evaluation case file is empty")
    return cases


def _validate_report(report, label):
    if not isinstance(report, dict) or report.get("schema_version") != 3:
        raise ValueError(f"{label} reasoning report has an unsupported schema")
    digest = report.get("benchmark_sha256")
    if not isinstance(digest, str) or len(digest) != 64 or any(c not in "0123456789abcdef" for c in digest):
        raise ValueError(f"{label} reasoning report has an invalid benchmark hash")
    total, passed, failed = report.get("total"), report.get("passed"), report.get("failed")
    if any(type(v) is not int for v in (total, passed, failed)) or total < 1 or passed < 0 or failed < 0:
        raise ValueError(f"{label} reasoning report has invalid counts")
    if passed + failed != total:
        raise ValueError(f"{label} reasoning report counts are inconsistent")
    rate = report.get("pass_rate")
    if not isinstance(rate, (int, float)) or not math.isfinite(rate) or not 0 <= rate <= 1:
        raise ValueError(f"{label} reasoning report has an invalid pass rate")
    if not math.isclose(rate, passed / total, rel_tol=0, abs_tol=1e-12):
        raise ValueError(f"{label} reasoning report pass rate does not match its counts")
    ids = report.get("case_ids")
    if not isinstance(ids, list) or len(ids) != total or len(set(ids)) != total:
        raise ValueError(f"{label} reasoning report case IDs are missing or inconsistent")
    metrics = report.get("category_metrics")
    if not isinstance(metrics, dict) or not metrics:
        raise ValueError(f"{label} reasoning report has no category metrics")
    category_total = category_passed = 0
    for category, metric in metrics.items():
        if not isinstance(category, str) or not isinstance(metric, dict):
            raise ValueError(f"{label} reasoning report has malformed category metrics")
        n, k, r = metric.get("total"), metric.get("passed"), metric.get("pass_rate")
        if type(n) is not int or type(k) is not int or n < 1 or k < 0 or k > n:
            raise ValueError(f"{label} reasoning report has invalid category counts")
        if not isinstance(r, (int, float)) or not math.isfinite(r) or not math.isclose(r, k / n, rel_tol=0, abs_tol=1e-12):
            raise ValueError(f"{label} reasoning report has inconsistent category pass rate")
        category_total += n
        category_passed += k
    if category_total != total or category_passed != passed:
        raise ValueError(f"{label} reasoning report category totals do not match overall totals")


def compare_reports(baseline, candidate):
    """Compare validated reports only when they cover the identical benchmark cases."""
    _validate_report(baseline, "Baseline")
    _validate_report(candidate, "Candidate")
    if baseline["benchmark_sha256"] != candidate["benchmark_sha256"]:
        raise ValueError("Cannot compare reasoning reports from different benchmark snapshots")
    if baseline["case_ids"] != candidate["case_ids"]:
        raise ValueError("Cannot compare reasoning reports with different case identities or ordering")
    base_categories = baseline["category_metrics"]
    next_categories = candidate["category_metrics"]
    if set(base_categories) != set(next_categories):
        raise ValueError("Cannot compare reports with different benchmark category sets")
    for key in base_categories:
        if base_categories[key]["total"] != next_categories[key]["total"]:
            raise ValueError("Cannot compare reports with different category case counts")
    return {
        "benchmark_sha256": baseline["benchmark_sha256"],
        "case_count": baseline["total"],
        "baseline_pass_rate": baseline["pass_rate"],
        "candidate_pass_rate": candidate["pass_rate"],
        "pass_rate_delta": candidate["pass_rate"] - baseline["pass_rate"],
        "category_deltas": {
            key: next_categories[key]["pass_rate"] - base_categories[key]["pass_rate"]
            for key in sorted(base_categories)
        },
        "limitations": "A score delta is only comparable for this fixed benchmark; it does not establish general reasoning improvement.",
    }


def write_report(report, path):
    target = Path(path)
    target.parent.mkdir(parents=True, exist_ok=True)
    # Unique same-directory temporary file avoids collisions between concurrent writers.
    fd, temporary_name = tempfile.mkstemp(prefix=target.name + ".", suffix=".tmp", dir=target.parent)
    try:
        with os.fdopen(fd, "w", encoding="utf-8") as stream:
            json.dump(report, stream, indent=2, ensure_ascii=False, allow_nan=False)
            stream.flush()
            os.fsync(stream.fileno())
        os.replace(temporary_name, target)
    except Exception:
        try:
            os.unlink(temporary_name)
        except FileNotFoundError:
            pass
        raise
    return target