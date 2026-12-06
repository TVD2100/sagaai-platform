---
type: Explanation
language: en
title: Architecture
description: The layers of SagaAI, the direction of dependencies, the transport-neutral core and the key architectural decisions.
tags: [architecture, design, explanation]
---

# Architecture

[Русский](../../ru/development/architecture.md) · [English](architecture.md) · [中文](../../cn/development/architecture.md)

A detailed description of every subsystem is in [ARCHITECTURE.md](../../../ARCHITECTURE.md).
What follows is what you need to understand before your first edit.

## Layers

```
dev_agent              агентный цикл, инструменты, память задач
      ↓
core.orchestration     запуск прогонов, делегирование, лимиты
      ↓
core.gateway           транспортно-нейтральный вход в ядро
      ↓
server/    sagaai/    ui/     три транспорта
```

**The direction of dependencies is checked by a test.** A reverse import is a
defect, not a stylistic quibble.

## Three transports, one core

| Transport | Package | Particularity |
| --- | --- | --- |
| The web interface | `ui/` | Streamlit |
| The HTTP API | `server/` | FastAPI, pydantic |
| The console | `sagaai/` | Without Streamlit and the HTTP stack |

`core.gateway` imports none of them. Therefore:

- the answer to the same request is identical regardless of the transport;
- the response shape is declared by models rather than assembled from keys on
  each side;
- the public JSON is pinned by golden tests and changes only together with the
  snapshot in the diff.

## Running a run

1. A transport builds a request and passes it to `core.gateway`.
2. The gateway resolves the employee, checks the scope, assembles the
   configuration.
3. `core.orchestration` creates the run, applies the limits, maintains the
   registry.
4. `dev_agent` executes the cycle of steps: model → tool → result.
5. The step events are returned to the transport for display.

## Storage

Two SQLite databases:

| Database | What | Why separately |
| --- | --- | --- |
| `sagaai.db` | Assistants, configuration, schedules, marketplace | Read often |
| `devagent.db` | Only employee dialogs | Written intensively |

The split allows writing employee conversations without blocking reads of the
rest.

The schema is maintained by Alembic revisions under a common driver. The platform
will not open a database with a mismatched schema.

## Files as the source of truth

Employees, assistants, knowledge bases, skills and connections live as
**folders** under `DATA_DIR`. The database indexes them but does not replace
them.

Consequences:

- deleting a folder means deleting the entity;
- an export is a copy of the folder;
- the marketplace installs and updates files, not rows in the database.

## Key decisions

### One process for the HTTP API

The run registry, the admission pool and the cancellation flags live in the
process memory. A second process would give cancellation that never reaches the
run, and doubled limits - without a single error. That is why there is exactly
one worker and why the instance lock exists.

### An editable installation is mandatory

The data directories are computed from the parent of the `core` package. In
wheel mode that is `site-packages`, and the platform starts without its built-in
employees. That is why only `pip install -e .` is supported.

### A transport-neutral gateway

Instead of "UI logic plus a thin wrapper for the API", the core was moved into a
separate layer. This is more expensive at the start and cheaper with every new
transport.

### Regular expressions instead of an AST in the command classifier

A deliberate trade-off: speed and the absence of false refusals in exchange for
the need for boundaries (the sandbox). The trade-off is documented rather than
hidden - see [Security](../operations/security.md).

## Architecture checks

| What is checked | Where |
| --- | --- |
| The direction of imports | Import tests |
| The gateway contract | golden tests |
| The DB schema and migrations | schema tests |
| The absence of Streamlit in core | Import tests |
| The type budget | `pyright_budget.json` |
| The size of large files | `refactor_budget.json` |

## Related sections

- [Code structure](code-layout.md)
- [Tests](testing.md)
- [ARCHITECTURE.md](../../../ARCHITECTURE.md) - the full description
