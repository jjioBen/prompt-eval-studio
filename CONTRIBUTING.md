# Contributing

Thanks for helping improve Prompt Eval Studio. Contributions of tests, documentation, bug fixes, and focused features are welcome.

## Before you start

- Search existing issues before opening a new one.
- For a significant feature, open an issue first to agree on scope.
- For security issues, follow [SECURITY.md](SECURITY.md) instead of filing a public issue.
- Follow the expectations in [CODE_OF_CONDUCT.md](CODE_OF_CONDUCT.md).

## Development setup

Requires Python 3.10 or newer. The test suite uses only the standard library:

```bash
python -m unittest discover -s tests -v
python -m pip install .
prompt-eval --help
```

## Pull requests

- Keep changes focused and explain the user-visible behavior.
- Add or update tests for behavior changes.
- Update documentation when flags, formats, or supported behavior changes.
- Do not commit credentials, private datasets, or generated reports.
- Do not add a runtime dependency without a clear, documented need.
- Confirm tests pass before requesting review.

By submitting a contribution, you agree that it may be distributed under this project's MIT license.
