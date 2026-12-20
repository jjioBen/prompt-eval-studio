import json
import tempfile
import unittest
from pathlib import Path

from prompt_eval_studio.engine import (
    EvaluationError,
    TestCase,
    load_cases,
    run_suite,
)


class TestCaseValidationTests(unittest.TestCase):
    def test_contains_all_requires_non_empty_string_list(self):
        with self.assertRaisesRegex(EvaluationError, "array of strings"):
            TestCase.from_dict(
                {"id": "bad", "prompt": "hello", "expected": "hello", "criterion": "contains_all"},
                1,
            )

    def test_unknown_criterion_is_rejected(self):
        with self.assertRaisesRegex(EvaluationError, "criterion"):
            TestCase.from_dict(
                {"id": "bad", "prompt": "hello", "expected": "hello", "criterion": "judge"},
                1,
            )


class SuiteTests(unittest.TestCase):
    def write_suite(self, content: str) -> Path:
        temporary = tempfile.NamedTemporaryFile(mode="w", encoding="utf-8", delete=False)
        self.addCleanup(Path(temporary.name).unlink, missing_ok=True)
        with temporary:
            temporary.write(content)
        return Path(temporary.name)

    def test_loads_suite_and_reports_duplicate_ids(self):
        suite = self.write_suite(
            '\n'.join(
                [
                    json.dumps({"id": "one", "prompt": "p", "expected": "answer"}),
                    json.dumps({"id": "one", "prompt": "p2", "expected": "answer"}),
                ]
            )
        )
        with self.assertRaisesRegex(EvaluationError, "duplicate id"):
            load_cases(suite)

    def test_run_suite_keeps_dataset_order_and_scores_criteria(self):
        cases = [
            TestCase("first", "p1", "yes", "exact"),
            TestCase("second", "p2", "ready", "contains"),
            TestCase("third", "p3", ("red", "blue"), "contains_all"),
        ]
        replies = {"p1": "yes", "p2": "all ready", "p3": "red and blue"}
        results = run_suite(cases, replies.__getitem__, concurrency=3)
        self.assertEqual([result.case_id for result in results], ["first", "second", "third"])
        self.assertEqual([result.passed for result in results], [True, True, True])

    def test_rejects_empty_suite_and_invalid_concurrency(self):
        with self.assertRaisesRegex(EvaluationError, "empty"):
            run_suite([], lambda prompt: prompt)
        with self.assertRaisesRegex(EvaluationError, "at least 1"):
            run_suite([TestCase("one", "p", "p")], lambda prompt: prompt, concurrency=0)


if __name__ == "__main__":
    unittest.main()
