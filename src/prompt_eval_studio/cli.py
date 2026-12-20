"""Command-line interface."""

from __future__ import annotations

import argparse
import json
import os
import sys
from pathlib import Path

from . import __version__
from .engine import EvaluationError, load_cases, run_suite
from .provider import OpenAICompatibleProvider


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="prompt-eval",
        description="Run reproducible prompt evaluations against an OpenAI-compatible API.",
    )
    parser.add_argument("--version", action="version", version=f"%(prog)s {__version__}")
    commands = parser.add_subparsers(dest="command", required=True)
    run_parser = commands.add_parser("run", help="run a JSONL evaluation suite")
    run_parser.add_argument("suite", type=Path, help="path to a JSON Lines test suite")
    run_parser.add_argument(
        "--model", default=os.environ.get("OPENAI_MODEL"), help="model name (or OPENAI_MODEL)"
    )
    run_parser.add_argument(
        "--base-url",
        default=os.environ.get("OPENAI_BASE_URL", "https://api.openai.com/v1"),
        help="API base URL (or OPENAI_BASE_URL)",
    )
    run_parser.add_argument(
        "--concurrency", type=int, default=1, help="maximum concurrent requests (default: 1)"
    )
    run_parser.add_argument(
        "--timeout", type=int, default=60, help="request timeout in seconds (default: 60)"
    )
    run_parser.add_argument("--output", type=Path, help="write the full JSON report to this path")
    return parser


def main(argv: list[str] | None = None) -> int:
    parser = build_parser()
    args = parser.parse_args(argv)
    if not args.model:
        parser.error("provide --model or set OPENAI_MODEL")
    if args.concurrency < 1:
        parser.error("--concurrency must be at least 1")
    if args.timeout < 1:
        parser.error("--timeout must be at least 1")

    api_key = os.environ.get("OPENAI_API_KEY")
    if not api_key:
        parser.error("set OPENAI_API_KEY in the environment")

    try:
        cases = load_cases(args.suite)
        provider = OpenAICompatibleProvider(
            base_url=args.base_url,
            api_key=api_key,
            model=args.model,
            timeout=args.timeout,
        )
        results = run_suite(cases, provider, concurrency=args.concurrency)
        passed = sum(result.passed for result in results)
        report = {
            "version": __version__,
            "model": args.model,
            "total": len(results),
            "passed": passed,
            "failed": len(results) - passed,
            "pass_rate": round(passed / len(results), 4),
            "results": [result.to_dict() for result in results],
        }
        if args.output:
            args.output.write_text(
                json.dumps(report, indent=2, ensure_ascii=False) + "\n", encoding="utf-8"
            )
        print(f"{passed}/{len(results)} passed ({report['pass_rate']:.0%})")
        if args.output:
            print(f"Report: {args.output}")
        return 0 if passed == len(results) else 1
    except (EvaluationError, OSError) as error:
        print(f"prompt-eval: {error}", file=sys.stderr)
        return 2


if __name__ == "__main__":
    raise SystemExit(main())
