"""Dataset loading and deterministic evaluation."""

from __future__ import annotations

import json
from concurrent.futures import ThreadPoolExecutor
from dataclasses import dataclass
from pathlib import Path
from typing import Callable


class EvaluationError(Exception):
    """Raised when a suite or model response cannot be evaluated."""


@dataclass(frozen=True)
class TestCase:
    case_id: str
    prompt: str
    expected: str | tuple[str, ...]
    criterion: str = "exact"

    @classmethod
    def from_dict(cls, data: object, line_number: int) -> TestCase:
        if not isinstance(data, dict):
            raise EvaluationError(f"Line {line_number}: expected a JSON object")

        case_id = data.get("id")
        prompt = data.get("prompt")
        expected = data.get("expected")
        criterion = data.get("criterion", "exact")

        if not isinstance(case_id, str) or not case_id.strip():
            raise EvaluationError(f"Line {line_number}: 'id' must be a non-empty string")
        if not isinstance(prompt, str) or not prompt.strip():
            raise EvaluationError(f"Line {line_number}: 'prompt' must be a non-empty string")
        if criterion not in {"exact", "contains", "contains_all"}:
            raise EvaluationError(
                f"Line {line_number}: criterion must be exact, contains, or contains_all"
            )
        if criterion == "contains_all":
            if (
                not isinstance(expected, list)
                or not expected
                or any(not isinstance(item, str) or not item for item in expected)
            ):
                raise EvaluationError(
                    f"Line {line_number}: 'expected' must be a non-empty array of strings "
                    "for contains_all"
                )
            expected_value: str | tuple[str, ...] = tuple(expected)
        else:
            if not isinstance(expected, str) or not expected:
                raise EvaluationError(
                    f"Line {line_number}: 'expected' must be a non-empty string"
                )
            expected_value = expected

        return cls(case_id=case_id, prompt=prompt, expected=expected_value, criterion=criterion)


@dataclass(frozen=True)
class CaseResult:
    case_id: str
    criterion: str
    expected: str | tuple[str, ...]
    actual: str
    passed: bool

    def to_dict(self) -> dict[str, object]:
        expected: str | list[str]
        expected = list(self.expected) if isinstance(self.expected, tuple) else self.expected
        return {
            "id": self.case_id,
            "criterion": self.criterion,
            "passed": self.passed,
            "expected": expected,
            "actual": self.actual,
        }


def load_cases(path: Path) -> list[TestCase]:
    """Load a JSON Lines suite and reject malformed or duplicate cases."""
    cases: list[TestCase] = []
    seen_ids: set[str] = set()
    try:
        with path.open(encoding="utf-8") as suite_file:
            for line_number, raw_line in enumerate(suite_file, start=1):
                if not raw_line.strip():
                    continue
                try:
                    data = json.loads(raw_line)
                except json.JSONDecodeError as error:
                    raise EvaluationError(
                        f"Line {line_number}: invalid JSON ({error.msg})"
                    ) from error
                case = TestCase.from_dict(data, line_number)
                if case.case_id in seen_ids:
                    raise EvaluationError(f"Line {line_number}: duplicate id {case.case_id!r}")
                seen_ids.add(case.case_id)
                cases.append(case)
    except OSError as error:
        raise EvaluationError(f"Cannot read suite {str(path)!r}: {error}") from error

    if not cases:
        raise EvaluationError(f"Suite {str(path)!r} contains no test cases")
    return cases


def _matches(case: TestCase, actual: str) -> bool:
    if case.criterion == "exact":
        return actual.strip() == case.expected
    if case.criterion == "contains":
        return isinstance(case.expected, str) and case.expected in actual
    return isinstance(case.expected, tuple) and all(
        expected_item in actual for expected_item in case.expected
    )


def run_suite(
    cases: list[TestCase], generate: Callable[[str], str], concurrency: int = 1
) -> list[CaseResult]:
    """Run cases concurrently while keeping results in dataset order."""
    if concurrency < 1:
        raise EvaluationError("Concurrency must be at least 1")
    if not cases:
        raise EvaluationError("Cannot run an empty test suite")

    def run_case(case: TestCase) -> CaseResult:
        actual = generate(case.prompt)
        if not isinstance(actual, str):
            raise EvaluationError(f"Model returned a non-text response for case {case.case_id!r}")
        return CaseResult(
            case_id=case.case_id,
            criterion=case.criterion,
            expected=case.expected,
            actual=actual,
            passed=_matches(case, actual),
        )

    with ThreadPoolExecutor(max_workers=concurrency) as executor:
        return list(executor.map(run_case, cases))
