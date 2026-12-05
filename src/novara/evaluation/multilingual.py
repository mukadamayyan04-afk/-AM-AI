"""Per-language evaluation aggregation for rights-cleared held-out benchmarks."""
from __future__ import annotations

import re
from collections import defaultdict

from .tasks import evaluate_responses

_LANGUAGE = re.compile(r"^[A-Za-z]{2,3}(?:-[A-Za-z0-9]{2,8})*$")


def evaluate_multilingual(cases, responder):
    """Run the existing deterministic checks and report metrics per language.

    This is a measurement harness, not a source of benchmark data or a claim
    that the model supports every language. Callers must supply reviewed,
    rights-cleared held-out cases.
    """
    rows = list(cases)
    if not rows:
        raise ValueError("Multilingual benchmark is empty")
    if len(rows) > 10000:
        raise ValueError("Multilingual benchmark exceeds the 10000-case limit")
    normalized = []
    seen = set()
    for index, case in enumerate(rows, 1):
        if not isinstance(case, dict):
            raise ValueError(f"Case {index} must be an object")
        language = case.get("language")
        if not isinstance(language, str) or not _LANGUAGE.fullmatch(language):
            raise ValueError(f"Case {index} needs a valid language tag")
        case_id = case.get("id")
        if case_id is None or not isinstance(case_id, (str, int)):
            raise ValueError(f"Case {index} needs a string or integer id")
        case_id = str(case_id)
        if case_id in seen:
            raise ValueError(f"Duplicate multilingual case id: {case_id}")
        seen.add(case_id)
        normalized.append({
            "id": case_id,
            "prompt": case.get("prompt"),
            "expected_contains": case.get("expected_contains", []),
            "forbidden_contains": case.get("forbidden_contains", []),
            "category": language,
        })
    report = evaluate_responses(normalized, responder)
    language_metrics = {}
    for language, metric in report["category_metrics"].items():
        language_metrics[language] = {
            "total": metric["total"],
            "passed": metric["passed"],
            "failed": metric["total"] - metric["passed"],
            "pass_rate": metric["pass_rate"],
        }
    report["language_metrics"] = language_metrics
    report["benchmark_type"] = "caller-supplied-held-out-multilingual"
    report["limitations"] = (
        "Per-language string-match regression metrics only. The caller is responsible "
        "for rights clearance, native-speaker review, representative sampling and "
        "held-out split integrity. Scores do not prove broad language competence."
    )
    return report
