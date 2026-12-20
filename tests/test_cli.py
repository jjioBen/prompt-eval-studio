import json
import os
import tempfile
import unittest
from contextlib import redirect_stderr, redirect_stdout
from io import StringIO
from pathlib import Path
from unittest.mock import patch

from prompt_eval_studio.cli import main


class CliTests(unittest.TestCase):
    def setUp(self):
        self.temporary = tempfile.TemporaryDirectory()
        self.addCleanup(self.temporary.cleanup)
        self.root = Path(self.temporary.name)
        self.suite = self.root / "suite.jsonl"
        self.suite.write_text(
            json.dumps({"id": "hello", "prompt": "hello", "expected": "Hello"}) + "\n",
            encoding="utf-8",
        )

    def test_runs_anthropic_provider_and_writes_report(self):
        report_path = self.root / "report.json"
        with (
            patch.dict(
                os.environ,
                {"ANTHROPIC_API_KEY": "test-key", "ANTHROPIC_MODEL": "claude-test"},
                clear=True,
            ),
            patch("prompt_eval_studio.cli.AnthropicProvider", return_value=lambda prompt: "Hello") as provider,
            redirect_stdout(StringIO()),
        ):
            result = main(
                [
                    "run",
                    str(self.suite),
                    "--provider",
                    "anthropic",
                    "--output",
                    str(report_path),
                ]
            )
        self.assertEqual(result, 0)
        provider.assert_called_once()
        report = json.loads(report_path.read_text(encoding="utf-8"))
        self.assertEqual(report["provider"], "anthropic")
        self.assertEqual(report["model"], "claude-test")
        self.assertEqual(report["pass_rate"], 1.0)

    def test_compare_returns_failure_for_regression(self):
        baseline = self.root / "baseline.json"
        candidate = self.root / "candidate.json"
        baseline.write_text(json.dumps({"results": [{"id": "a", "passed": True}]}))
        candidate.write_text(json.dumps({"results": [{"id": "a", "passed": False}]}))
        with redirect_stdout(StringIO()):
            result = main(["compare", str(baseline), str(candidate)])
        self.assertEqual(result, 1)

    def test_repeat_marks_inconsistent_cases_as_flaky(self):
        report_path = self.root / "repeated-report.json"
        responses = iter(("Hello", "Not hello"))
        with (
            patch.dict(
                os.environ,
                {"OPENAI_API_KEY": "test-key", "OPENAI_MODEL": "test-model"},
                clear=True,
            ),
            patch(
                "prompt_eval_studio.cli.OpenAICompatibleProvider",
                return_value=lambda prompt: next(responses),
            ),
            redirect_stdout(StringIO()),
        ):
            result = main(
                [
                    "run",
                    str(self.suite),
                    "--repeat",
                    "2",
                    "--output",
                    str(report_path),
                ]
            )
        self.assertEqual(result, 1)
        report = json.loads(report_path.read_text(encoding="utf-8"))
        self.assertEqual(report["repeats"], 2)
        self.assertEqual(report["flaky_cases"], 1)
        self.assertEqual(report["results"][0]["passed_attempts"], 1)
        self.assertEqual(
            [attempt["passed"] for attempt in report["results"][0]["attempts"]],
            [True, False],
        )

    def test_missing_api_key_is_an_actionable_error(self):
        error = StringIO()
        with (
            patch.dict(os.environ, {}, clear=True),
            redirect_stderr(error),
        ):
            result = main(["run", str(self.suite), "--model", "example"])
        self.assertEqual(result, 2)
        self.assertIn("OPENAI_API_KEY", error.getvalue())


if __name__ == "__main__":
    unittest.main()
