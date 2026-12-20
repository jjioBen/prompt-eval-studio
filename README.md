# Prompt Eval Studio

[![CI](https://github.com/jjioBen/prompt-eval-studio/actions/workflows/ci.yml/badge.svg)](https://github.com/jjioBen/prompt-eval-studio/actions/workflows/ci.yml)
[![License: MIT](https://img.shields.io/badge/License-MIT-blue.svg)](LICENSE)
[![Python 3.10+](https://img.shields.io/badge/python-3.10%2B-blue.svg)](https://www.python.org/)

**Open-source regression tests for AI prompts.** Run the same versioned test cases against Anthropic Claude or an OpenAI-compatible model API, save reproducible JSON reports, and catch prompt regressions before shipping.

Prompt Eval Studio is built for teams and community projects that need small, reviewable prompt test suites—not another hosted platform. It runs locally, has no runtime dependencies, and sends requests only to the provider you configure.

## What it does

- **Run prompt test cases** from readable JSON Lines datasets.
- **Use Claude directly** through Anthropic's Messages API, or choose an OpenAI-compatible chat-completions API.
- **Score deterministic checks**: exact match, substring, and required substrings.
- **Compare saved runs** to list regressions, improvements, and changed test sets; regression comparisons return a non-zero exit code for CI.
- **Automate checks** with GitHub Actions or another CI system using machine-readable JSON reports.
- **Keep control of your data**: no hosted service, telemetry, database, or runtime dependencies.

## Quick start

Requires Python 3.10 or newer.

```bash
git clone https://github.com/jjioBen/prompt-eval-studio.git
cd prompt-eval-studio
python -m pip install .
```

### Run a suite with Claude

```bash
export ANTHROPIC_API_KEY="your-api-key"
export ANTHROPIC_MODEL="your-claude-model"
prompt-eval run examples/basic.jsonl --provider anthropic --output report.json
```

### Run with an OpenAI-compatible provider

```bash
export OPENAI_API_KEY="your-api-key"
export OPENAI_MODEL="your-model-name"
prompt-eval run examples/basic.jsonl --output report.json
```

Set `OPENAI_BASE_URL` or pass `--base-url` to use another compatible API, including a self-hosted endpoint.

Each case makes a billable model request. The command exits `0` when all cases pass, `1` when one or more fail, and `2` for invalid input or an API error.

## Define a test suite

Create a UTF-8 JSON Lines (`.jsonl`) file with one case per line:

```json
{"id":"greeting","prompt":"Say hello in one word.","expected":"Hello","criterion":"exact"}
{"id":"language","prompt":"Reply in French: Good morning","expected":"Bonjour","criterion":"contains"}
{"id":"required-facts","prompt":"Name two colors: red and blue.","expected":["red","blue"],"criterion":"contains_all"}
```

Every case needs a unique, non-empty `id`, a non-empty `prompt`, and an `expected` value.

| Criterion | `expected` type | Pass condition |
| --- | --- | --- |
| `exact` (default) | string | Response matches after trimming outer whitespace |
| `contains` | string | Response contains the expected substring |
| `contains_all` | non-empty array of strings | Response contains every listed substring |

These are deterministic checks, not a substitute for human review or a semantic quality assessment. Choose prompts and expectations that are robust to normal model variation.

## Compare runs and catch regressions

Keep a known-good report, then run a candidate with the same suite:

```bash
prompt-eval run examples/basic.jsonl --provider anthropic --output baseline.json
# Make a prompt change, then run the suite again:
prompt-eval run examples/basic.jsonl --provider anthropic --output candidate.json
prompt-eval compare baseline.json candidate.json --output comparison.json
```

Comparison reports show changed pass rates, case-level regressions and improvements, and added or removed case IDs. The compare command exits `1` if any previously passing case regressed or a baseline case was removed. It exits `0` otherwise, including when a new case was added; review added cases as part of your change.

## GitHub Actions

Store API keys as repository Actions secrets, never in the workflow or test suite. For example:

```yaml
- name: Install Prompt Eval Studio
  run: python -m pip install .
- name: Run prompt regression suite
  env:
    ANTHROPIC_API_KEY: ${{ secrets.ANTHROPIC_API_KEY }}
    ANTHROPIC_MODEL: ${{ vars.ANTHROPIC_MODEL }}
  run: prompt-eval run tests/prompts.jsonl --provider anthropic --output report.json
```

Model calls can incur cost on every CI run. Use a small, purpose-built suite and scope the workflow to relevant changes. Review your organization's policies before sending test data to an external provider.

## CLI and configuration

```text
prompt-eval run SUITE [--provider openai|anthropic] [--model MODEL]
                      [--base-url URL] [--concurrency N]
                      [--timeout SECONDS] [--output PATH]
prompt-eval compare BASELINE CANDIDATE [--output PATH]
```

| Setting | OpenAI-compatible | Anthropic |
| --- | --- | --- |
| API key | `OPENAI_API_KEY` | `ANTHROPIC_API_KEY` |
| Model | `OPENAI_MODEL` or `--model` | `ANTHROPIC_MODEL` or `--model` |
| API root | `OPENAI_BASE_URL` or `--base-url` | `ANTHROPIC_BASE_URL` or `--base-url` |

`--provider` defaults to `openai`; `LLM_PROVIDER` can set the default. The default OpenAI-compatible API root is `https://api.openai.com/v1`; the Anthropic API root is `https://api.anthropic.com/v1`. Concurrency defaults to `1`, and request timeout defaults to `60` seconds. Parallel requests can trigger provider rate limits.

Reports include model responses and expected strings. Inspect reports before sharing them; do not include credentials, personal information, or confidential data in prompts or fixtures unless you are authorized to send them to the selected provider.

## Contributing

We welcome bug reports, documentation improvements, provider compatibility feedback, and focused pull requests. Start with [CONTRIBUTING.md](CONTRIBUTING.md), review open issues, and open an issue before proposing a large feature. See [SECURITY.md](SECURITY.md) for private vulnerability reporting.

For ideas, tradeoffs, and community discussion, use the repository's GitHub Discussions. Contributions should include tests and user-facing documentation where appropriate.

## Project status and program transparency

This is an independent community project. It is not affiliated with Anthropic, and publishing it does not imply endorsement or eligibility for Claude for OSS or any other program. Program requirements and selection decisions are made by the program operator and may change; applicants should verify current official terms and accurately describe their own project usage and contributions.

The project is early-stage. Adoption, maintenance activity, and community impact should be demonstrated over time; they must not be inferred from this README or claimed without evidence.

## العربية

**Prompt Eval Studio** أداة مفتوحة المصدر لاختبار تغييرات المطالبات قبل إطلاقها. تشغّل مجموعة اختبارات JSONL على Claude عبر واجهة Anthropic أو على واجهات متوافقة مع OpenAI، وتقارن التقارير لاكتشاف حالات التراجع والتحسن. تعمل محليًا بلا خدمة مستضافة أو اعتماديات تشغيل إضافية.

تُرسل المطالبات إلى مزوّد النموذج الذي تختاره وقد تترتب عليها تكلفة. لا تضع مفاتيح API أو بيانات شخصية أو سرية في ملفات الاختبار أو التقارير.

المشروع مستقل وغير تابع لـ Anthropic، ولا يضمن الأهلية أو القبول في Claude for OSS أو أي برنامج آخر. راجع الشروط الرسمية الحالية، ووضّح نشاطك واستخدام المجتمع بصدق عند التقديم.

## License

MIT. See [LICENSE](LICENSE).
