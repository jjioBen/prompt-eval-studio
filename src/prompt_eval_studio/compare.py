"""Comparison of saved evaluation reports."""

from __future__ import annotations

import json
from pathlib import Path

from .engine import EvaluationError


def load_report(path: Path) -> dict[str, object]:
    try:
        report = json.loads(path.read_text(encoding="utf-8"))
    except OSError as error:
        raise EvaluationError(f"Cannot read report {str(path)!r}: {error}") from error
    except json.JSONDecodeError as error:
        raise EvaluationError(f"Report {str(path)!r} is invalid JSON") from error
    if not isinstance(report, dict) or not isinstance(report.get("results"), list):
        raise EvaluationError(f"Report {str(path)!r} must contain a results array")
    return report


def _index_results(report: dict[str, object], name: str) -> dict[str, bool]:
    results = report["results"]
    if not isinstance(results, list):
        raise EvaluationError(f"{name} report must contain a results array")
    indexed: dict[str, bool] = {}
    for result in results:
        if not isinstance(result, dict):
            raise EvaluationError(f"{name} report contains an invalid result")
        case_id = result.get("id")
        passed = result.get("passed")
        if not isinstance(case_id, str) or not case_id or not isinstance(passed, bool):
            raise EvaluationError(f"{name} report results require string ids and boolean passed")
        if case_id in indexed:
            raise EvaluationError(f"{name} report contains duplicate case id {case_id!r}")
        indexed[case_id] = passed
    if not indexed:
        raise EvaluationError(f"{name} report contains no results")
    return indexed


def compare_reports(
    baseline: dict[str, object], candidate: dict[str, object]
) -> dict[str, object]:
    baseline_results = _index_results(baseline, "Baseline")
    candidate_results = _index_results(candidate, "Candidate")
    shared_ids = baseline_results.keys() & candidate_results.keys()
    regressions = sorted(
        case_id
        for case_id in shared_ids
        if baseline_results[case_id] and not candidate_results[case_id]
    )
    improvements = sorted(
        case_id
        for case_id in shared_ids
        if not baseline_results[case_id] and candidate_results[case_id]
    )
    added = sorted(candidate_results.keys() - baseline_results.keys())
    removed = sorted(baseline_results.keys() - candidate_results.keys())
    baseline_passed = sum(baseline_results.values())
    candidate_passed = sum(candidate_results.values())
    return {
        "baseline_total": len(baseline_results),
        "baseline_passed": baseline_passed,
        "candidate_total": len(candidate_results),
        "candidate_passed": candidate_passed,
        "pass_rate_delta": round(
            candidate_passed / len(candidate_results)
            - baseline_passed / len(baseline_results),
            4,
        ),
        "regressions": regressions,
        "improvements": improvements,
        "added_cases": added,
        "removed_cases": removed,
    }
