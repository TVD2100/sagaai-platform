---
type: How-to
language: en
title: Tests
description: How the SagaAI test suite is organised, which tiers exist, how to run them and what to do when the regression fails.
tags: [testing, pytest, how-to]
---

# Tests

[Русский](../../ru/development/testing.md) · [English](testing.md) · [中文](../../cn/development/testing.md)

## Running

```bash
# весь набор
python3 -m pytest

# один файл
python3 -m pytest tests/test_apply_patch.py

# одна функция
python3 -m pytest tests/test_apply_patch.py::test_exact_anchor
```

All tests are run **from the root of the copy**: the import paths and the
configuration must match the published build.

## How the suite is organised

| Folder | What it contains |
| --- | --- |
| `tests/` | Unit and integration tests |
| `tests/scenarios/` | Scenario tests along user paths |
| `tests/conftest.py` | Shared fixtures |
| `tests/_test_isolation.py` | Protection against state leakage |

A file name describes the area: `test_agent_loop_*`, `test_marketplace_*`,
`test_rag_*`, `test_sandbox_*` and so on.

## Verification tiers

| Tier | What it checks |
| --- | --- |
| Unit | A single function or class |
| Integration | The interaction of modules |
| Contract | The shape of the public JSON (golden) |
| Scenario | A user path end to end |
| Import | The direction of dependencies and the absence of forbidden imports |

## Isolation

**If the full suite fails while individual tests pass, the first hypothesis is
isolation, not a regression.**

Typical causes:

- leaked entries in `sys.modules` (`core.*`, `storage.*`, `ui.*`);
- cached database engines;
- a monkeypatch not removed between files;
- a shared temporary directory.

Check `sys.modules` for unexpected entries and restore the state through the
available test mechanisms.

## Writing rules

### A test checks behaviour, not implementation

Bad:

```python
def test_render(mocker):
    st = mocker.patch("ui.app.st")
    render_page()
    # ничего не проверяем
```

Good:

```python
def test_render(mocker):
    st = mocker.patch("ui.app.st")
    render_page()
    st.title.assert_called_once_with("Заголовок")
```

**A test with a mock must assert the call.** Otherwise it only proves that the
code did not crash.

### A defect test fails before the fix

The order for fixing a bug:

1. Write a test that reproduces the defect.
2. Make sure it **fails**.
3. Fix it.
4. Make sure it passes.

### A scenario test goes through the public entry point

Not through an internal helper, but through what a person uses: a page, an API
route, a console command.

### The given → when → then wording

```python
def test_license_file_is_canonical():
    """given the repository, when LICENSE is opened, then it is canonical."""
```

## Tests of external processes

If a test calls Node.js, a shell command or another process, wrap it in a thin
Python test with `subprocess.run` and a `returncode` check. This lets the same
`pytest` run it without a separate runner.

## Golden snapshots

The public JSON API is pinned by golden tests. A change to the response shape
passes only together with an updated snapshot in the diff - otherwise it is a
contract regression.

## Tests and artifacts

Tests create runtime directories in the installation root (`DATA_DIR` defaults to
the root). After a run, check that the working folder is not littered:
`__pycache__`, `*.db`, `logs/`, `history/`.

## Checking before a commit

```bash
python3 -m ruff check .
python3 -m pytest -q
```

Or with a single command - all the gates:

```bash
python3 scripts/ci_check.py
```

## Related sections

- [Continuous integration](ci.md)
- [Architecture](architecture.md)
- [DevAgent workflow](../agents/dev-agent-workflow.md)
