---
type: Reference
language: en
title: Continuous integration
description: What scripts/ci_check.py and SagaAI CI check - quality gates, budgets, the composition of the checks.
tags: [ci, quality, reference]
---

# Continuous integration

[Русский](../../ru/development/ci.md) · [English](ci.md) · [中文](../../cn/development/ci.md)

All quality gates are collected in **one script**, so that the local and the
server run cannot diverge.

```bash
python3 scripts/ci_check.py
```

The same script is invoked by GitHub Actions on every push to `main` and on
every pull request.

## The checks

| Check | What it does |
| --- | --- |
| `ruff` | The linter according to `ruff.toml` |
| `types` | Pyright in `basic` mode against a budget of findings |
| `budget` | The structural budget of large files |
| `manifest` | Verification of the version manifest |
| `lock` | Consistency of the dependencies with the lock file |
| `tests` | The whole test suite in one process |

## Usage

```bash
python3 scripts/ci_check.py --list           # имена проверок
python3 scripts/ci_check.py --only ruff      # подмножество
python3 scripts/ci_check.py --only tests
```

## Budgets instead of zero

Two checks hold not zero findings but a **budget**:

### `pyright_budget.json`

The number of typing findings may fall but not grow. The budget allows working
without a thousand-line refactor, but does not allow degrading.

Lowering the budget is the intended direction.

### `refactor_budget.json`

The structural budget of large files: growth of a file beyond the budget is a
signal to split it, not a prohibition.

## The linter

```bash
python3 -m ruff check .
python3 -m ruff format --check --diff .
```

The configuration is `ruff.toml` in the root. Do not override the rules with
command-line flags: the project config is the only authority.

Violations in new code are fixed, not suppressed. `# noqa` is acceptable only
with a rule code and a reason.

**Autoformatting is applied only to the files the task changes anyway.**

## The manifest

```bash
python3 scripts/verify_manifest.py
```

Checks that every published file is registered and that the version and sha256
are current. A file missing from the manifest is an **error**, not a warning: CI
will go red.

## Dependencies

It checks that the bounds declared in `requirements.txt` are consistent with
`requirements.lock` and with the registry of minimums in the code.

Rebuilding the lock:

```bash
pip-compile --generate-hashes -o requirements.lock \
    requirements.txt requirements-api.txt
```

Rebuilding must be done **under Python 3.12** - under the same version CI runs
on.

## What to do when it fails

| Check | Typical cause |
| --- | --- |
| `ruff` | Style, an unused import, a long line |
| `types` | The budget is exceeded - a new typing finding |
| `budget` | A file grew beyond its structural budget |
| `manifest` | A new file is not registered or its hash is stale |
| `lock` | The version bounds were edited without rebuilding the lock |
| `tests` | Check isolation first, then the code |

## Related sections

- [Tests](testing.md)
- [Release](release.md)
- [Code structure](code-layout.md)
