# Contributing

## Setup

```bash
pip install -e . pytest ruff jsonschema
```

## Before you open a pull request

```bash
ruff check .
pytest -q
```

## Adding a rule

1. Write a failing test in `tests/` with a minimal example that should be flagged.
2. Add a test with a similar but harmless example that must **not** be flagged.
3. Implement the rule in `agentscan/rules.py`.
4. Add a line to `CHANGELOG.md` under *Unreleased*.

Keep each commit small and passing. One rule, its tests and its changelog line make one commit.

## Secrets in test fixtures

Never commit a real credential, even a revoked one. Build fake tokens in code
(for example `"ghp_" + "a" * 36`) so secret scanners on this repository stay quiet.
