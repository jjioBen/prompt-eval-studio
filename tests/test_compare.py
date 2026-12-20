import unittest

from prompt_eval_studio.compare import compare_reports
from prompt_eval_studio.engine import EvaluationError


class CompareTests(unittest.TestCase):
    def test_detects_regressions_improvements_and_dataset_changes(self):
        baseline = {
            "results": [
                {"id": "stable", "passed": True},
                {"id": "regressed", "passed": True},
                {"id": "improved", "passed": False},
                {"id": "removed", "passed": True},
            ]
        }
        candidate = {
            "results": [
                {"id": "stable", "passed": True},
                {"id": "regressed", "passed": False},
                {"id": "improved", "passed": True},
                {"id": "added", "passed": True},
            ]
        }
        result = compare_reports(baseline, candidate)
        self.assertEqual(result["regressions"], ["regressed"])
        self.assertEqual(result["improvements"], ["improved"])
        self.assertEqual(result["added_cases"], ["added"])
        self.assertEqual(result["removed_cases"], ["removed"])
        self.assertEqual(result["pass_rate_delta"], 0.0)

    def test_rejects_duplicate_case_ids(self):
        report = {"results": [{"id": "same", "passed": True}, {"id": "same", "passed": False}]}
        with self.assertRaisesRegex(EvaluationError, "duplicate case id"):
            compare_reports(report, {"results": [{"id": "same", "passed": True}]})


if __name__ == "__main__":
    unittest.main()
