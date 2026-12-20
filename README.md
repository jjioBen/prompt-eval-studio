# Prompt Eval Studio

[![CI](https://github.com/jjioBen/prompt-eval-studio/actions/workflows/ci.yml/badge.svg)](https://github.com/jjioBen/prompt-eval-studio/actions/workflows/ci.yml)
[![License: MIT](https://img.shields.io/badge/License-MIT-blue.svg)](LICENSE)

**A small, reproducible command-line toolkit for checking whether LLM prompt changes still produce the outputs you expect.** Keep test cases in version control, run them against any OpenAI-compatible chat-completions API, and save machine-readable results for review.

## Why?

Prompt changes can quietly break important behavior. Prompt Eval Studio makes a basic regression suite easy to create and run, without a hosted service, database, or runtime dependency.

## Quick start

Requires Python 3.10 or newer.

```bash
git clone https://github.com/jjioBen/prompt-eval-studio.git
cd prompt-eval-studio
python -m pip install .
export OPENAI_API_KEY="your-api-key"
export OPENAI_MODEL="your-model-name"
prompt-eval run examples/basic.jsonl --output report.json
```

The sample suite includes exact-match, substring, and multi-keyword checks. The command exits with status `0` when every case passes, `1` when one or more checks fail, and `2` for an invalid suite or API error. Use `--base-url` or `OPENAI_BASE_URL` for another compatible provider.

> **Cost and privacy:** Each case sends its prompt to the configured model provider and may incur charges. Do not put secrets, personal data, or confidential material in a suite unless you are authorized to share it with that provider. API keys are read from the environment and are never included in the report.

## Write a test suite

Create a UTF-8 JSON Lines (`.jsonl`) file with one case per line:

```json
{"id":"greeting","prompt":"Say hello in one word.","expected":"Hello","criterion":"exact"}
{"id":"language","prompt":"Reply in French: Good morning","expected":"Bonjour","criterion":"contains"}
{"id":"required-facts","prompt":"Name two colors: red and blue.","expected":["red","blue"],"criterion":"contains_all"}
```

Each case requires a unique, non-empty `id`, a `prompt`, and an `expected` value. Supported criteria:

| Criterion | `expected` | Pass condition |
| --- | --- | --- |
| `exact` (default) | string | Response matches after trimming outer whitespace |
| `contains` | string | Response contains the expected substring |
| `contains_all` | non-empty array of strings | Response contains every listed substring |

## Options

```text
prompt-eval run SUITE [--model MODEL] [--base-url URL]
                      [--concurrency N] [--timeout SECONDS] [--output PATH]
```

- `OPENAI_API_KEY` is required. Set it in your shell or secret manager; avoid putting it in command history.
- `--model` or `OPENAI_MODEL` selects the model.
- `--base-url` or `OPENAI_BASE_URL` sets the API root (default: `https://api.openai.com/v1`).
- `--concurrency` sets the maximum simultaneous requests (default: `1`). Higher concurrency may increase provider rate-limit errors.
- `--timeout` sets the request timeout in seconds (default: `60`).
- `--output` writes a JSON report containing per-case expected and actual responses.

## Development

No third-party packages are needed to run tests:

```bash
python -m unittest discover -s tests -v
python -m pip install .
prompt-eval --help
```

Contributions are welcome. Read [CONTRIBUTING.md](CONTRIBUTING.md) before opening an issue or pull request. Please report security concerns privately as described in [SECURITY.md](SECURITY.md).

## Roadmap

- Provider adapters beyond the OpenAI-compatible chat-completions format
- Baseline comparison and clearer prompt-change diffs
- Optional semantic or model-graded evaluators
- More dataset and report formats

Roadmap items are proposals, not promises. Please open an issue to discuss use cases or contribute a focused pull request.

## العربية

**Prompt Eval Studio** أداة مفتوحة المصدر لاختبار المطالبات ومقارنة نتائج نماذج اللغة عبر مجموعة اختبارات محفوظة بصيغة JSONL. تدعم فحوصات التطابق التام واحتواء النص والكلمات المطلوبة، وتعمل مع واجهات متوافقة مع OpenAI. استخدم متغيرات البيئة للمفاتيح، ولا ترسل بيانات سرية إلى مزود النموذج.

هذا المشروع مستقل ولا يضمن الأهلية أو القبول في أي برنامج منح أو اشتراك مجاني.

## License

MIT. See [LICENSE](LICENSE).
