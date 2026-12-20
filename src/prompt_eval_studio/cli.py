"""Command-line interface."""

from __future__ import annotations

import argparse
import json
import os
import sys
from pathlib import Path

from . import __version__
from .compare import compare_reports, load_report
from .engine import EvaluationError, load_cases, run_suite
from .provider import AnthropicProvider, OpenAICompatibleProvider


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="prompt-eval",
        description="Run and compare reproducible LLM prompt evaluations.",
    )
    parser.add_argument("--version", action="version", version=f"%(prog)s {__version__}")
    commands = parser.add_subparsers(dest="command", required=True)

    run_parser = commands.add_parser("run", help="run a JSONL evaluation suite")
    run_parser.add_argument("suite", type=Path, help="path to a JSON Lines test suite")
    run_parser.add_argument(
        "--provider",
        choices=("openai", "anthropic"),
        default=os.environ.get("LLM_PROVIDER", "openai"),
        help="model API provider (default: openai)",
    )
    run_parser.add_argument("--model", help="model name; defaults to provider-specific env var")
    run_parser.add_argument("--base-url", help="API base URL; defaults to provider-specific env var")
    run_parser.add_argument(
        "--concurrency", type=int, default=1, help="maximum concurrent requests (default: 1)"
    )
    run_parser.add_argument(
        "--timeout", type=int, default=60, help="request timeout in seconds (default: 60)"
    )
    run_parser.add_argument(
        "--repeat",
        type=int,
        default=1,
        help="number of times to run every case (default: 1)",
    )
    run_parser.add_argument("--output", type=Path, help="write the full JSON report to this path")

    compare_parser = commands.add_parser(
        "compare", help="compare two JSON reports and identify regressions"
    )
    compare_parser.add_argument("baseline", type=Path, help="previous JSON evaluation report")
    compare_parser.add_argument("candidate", type=Path, help="new JSON evaluation report")
    compare_parser.add_argument("--output", type=Path, help="write the comparison JSON to this path")
    return parser


def _run(args: argparse.Namespace) -> int:
    provider_name = args.provider
    if provider_name not in {"openai", "anthropic"}:
        raise EvaluationError("Provider must be 'openai' or 'anthropic'")
    if provider_name == "anthropic":
        api_key = os.environ.get("ANTHROPIC_API_KEY")
        model = args.model or os.environ.get("ANTHROPIC_MODEL")
        base_url = (
            args.base_url
            or os.environ.get("ANTHROPIC_BASE_URL")
            or "https://api.anthropic.com/v1"
        )
    else:
        api_key = os.environ.get("OPENAI_API_KEY")
        model = args.model or os.environ.get("OPENAI_MODEL")
        base_url = args.base_url or os.environ.get("OPENAI_BASE_URL") or "https://api.openai.com/v1"

    if not model:
        raise EvaluationError(
            f"Set --model or the {provider_name.upper()}_MODEL environment variable"
        )
    if not api_key:
        raise EvaluationError(f"Set {provider_name.upper()}_API_KEY in the environment")
    if args.concurrency < 1:
        raise EvaluationError("--concurrency must be at least 1")
    if args.timeout < 1:
        raise EvaluationError("--timeout must be at least 1")
    if args.repeat < 1:
        raise EvaluationError("--repeat must be at least 1")

    cases = load_cases(args.suite)
    provider_class = AnthropicProvider if provider_name == "anthropic" else OpenAICompatibleProvider
    provider = provider_class(
        base_url=base_url,
        api_key=api_key,
        model=model,
        timeout=args.timeout,
    )
    repeated_results = [
        run_suite(cases, provider, concurrency=args.concurrency) for _ in range(args.repeat)
    ]
    results = []
    for case_index, case in enumerate(cases):
        attempts = [run[case_index] for run in repeated_results]
        passed_attempts = sum(result.passed for result in attempts)
        expected = list(case.expected) if isinstance(case.expected, tuple) else case.expected
        results.append(
            {
                "id": case.case_id,
                "criterion": case.criterion,
                "expected": expected,
                "actual": attempts[-1].actual,
                "passed": passed_attempts == args.repeat,
                "passed_attempts": passed_attempts,
                "total_attempts": args.repeat,
                "flaky": 0 < passed_attempts < args.repeat,
                "attempts": [
                    {"passed": result.passed, "actual": result.actual} for result in attempts
                ],
            }
        )
    passed = sum(result["passed"] for result in results)
    flaky_cases = sum(result["flaky"] for result in results)
    report = {
        "version": __version__,
        "provider": provider_name,
        "model": model,
        "repeats": args.repeat,
        "total": len(results),
        "passed": passed,
        "failed": len(results) - passed,
        "flaky_cases": flaky_cases,
        "pass_rate": round(passed / len(results), 4),
        "results": results,
    }
    if args.output:
        args.output.write_text(
            json.dumps(report, indent=2, ensure_ascii=False) + "\n", encoding="utf-8"
        )
    print(f"{passed}/{len(results)} passed ({report['pass_rate']:.0%})")
    if flaky_cases:
        print(f"Inconsistent cases: {flaky_cases}")
    if args.output:
        print(f"Report: {args.output}")
    return 0 if passed == len(results) else 1


def _compare(args: argparse.Namespace) -> int:
    comparison = compare_reports(load_report(args.baseline), load_report(args.candidate))
    if args.output:
        args.output.write_text(
            json.dumps(comparison, indent=2, ensure_ascii=False) + "\n", encoding="utf-8"
        )
    print(
        f"Pass rate: {comparison['baseline_passed']}/{comparison['baseline_total']} -> "
        f"{comparison['candidate_passed']}/{comparison['candidate_total']} "
        f"(delta {comparison['pass_rate_delta']:+.1%})"
    )
    print(
        f"Regressions: {len(comparison['regressions'])}; "
        f"improvements: {len(comparison['improvements'])}; "
        f"added: {len(comparison['added_cases'])}; "
        f"removed: {len(comparison['removed_cases'])}"
    )
    if args.output:
        print(f"Comparison: {args.output}")
    return 1 if comparison["regressions"] or comparison["removed_cases"] else 0


def main(argv: list[str] | None = None) -> int:
    parser = build_parser()
    args = parser.parse_args(argv)
    try:
        if args.command == "run":
            return _run(args)
        return _compare(args)
    except (EvaluationError, OSError) as error:
        print(f"prompt-eval: {error}", file=sys.stderr)
        return 2


if __name__ == "__main__":
    raise SystemExit(main())
