# Contributing

Thanks for helping improve simulated-users. This guide gets you from a fresh
clone to a passing test run.

## Setup

```bash
pip install -r requirements.txt
playwright install chromium   # skip if you already have Chromium; or set CHROMIUM_PATH
```

`requirements.txt` installs `uiautomation` (used on Windows) and the other
runtime dependencies.

## Running the tests

```bash
python -m pytest
```

Tests live in `tests/`. Please add or update tests for any behaviour you change.

## Before you open a pull request

- Run `python -m pytest` and make sure it passes.
- Keep changes focused; one logical change per pull request.
- Update `README.md` if you change usage or add a feature.
- Describe what you changed and how you verified it in the PR description.