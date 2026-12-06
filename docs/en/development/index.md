---
type: Reference
language: en
title: Development
description: The SagaAI architecture, code structure, tests, continuous integration and releasing a version.
tags: [development, architecture, testing]
---

# Development

[Русский](../../ru/development/index.md) · [English](index.md) · [中文](../../cn/development/index.md)

A section for those who change the platform itself: how the code is organised,
which boundaries must not be crossed and how to verify that a change is correct.

## Pages

- [Architecture](architecture.md) - layers, the direction of dependencies, key decisions.
- [Code structure](code-layout.md) - what lives in which package.
- [Tests](testing.md) - tiers, isolation, how to run them.
- [Continuous integration](ci.md) - what `ci_check.py` and CI check.
- [Release](release.md) - manifest, signature, publication.
- [Documentation conventions](readme-guidelines.md) - how to write README and docs.

## Three rules

1. **The direction of dependencies.** `server/` → `core.gateway` → `core.orchestration`
   → `dev_agent`. There are no reverse imports.
2. **`core.gateway` does not depend on transports.** Neither Streamlit, nor FastAPI,
   nor pydantic.
3. **Every file of a package is versioned.** Editing a file raises its version in
   the manifest.

## Developer quick start

```bash
pip install -e ".[api,documents,selenium,ssh,dev]"
python3 scripts/ci_check.py
```

`ci_check.py` runs all quality gates in one process - the same script is invoked
in CI.

## Related sections

- [Installation](../getting-started/installation.md)
- [Data layout](../operations/data-layout.md)
