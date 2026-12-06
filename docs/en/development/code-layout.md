---
type: Reference
language: en
title: Code structure
description: What lives in each SagaAI package - the purpose of the directories and key modules.
tags: [code, layout, reference]
---

# Code structure

[Русский](../../ru/development/code-layout.md) · [English](code-layout.md) · [中文](../../cn/development/code-layout.md)

The full file map is in [PROJECT_MAP.md](../../../PROJECT_MAP.md). What follows is
the purpose of the large blocks.

## Top level

| Path | Purpose |
| --- | --- |
| `app.py` | The Streamlit entry point |
| `core/` | Business logic without a dependency on Streamlit |
| `ui/` | Interface pages |
| `server/` | The HTTP API (FastAPI) |
| `sagaai/` | The console command |
| `storage/` | ORM models, repositories, migrations |
| `dev_agent/` | The agent loop and tools |
| `defaults/` | Shipped data: prompts, localizations, services |
| `langs/` | Legacy localizations (compatibility) |
| `services/` | Legacy service definitions |
| `tests/` | The test suite |
| `scripts/` | Maintenance scripts |
| `migrations/` | Alembic revisions |
| `keys/` | Public signing keys |

## `core/`

| Module group | Purpose |
| --- | --- |
| `api_*` | The HTTP client to the model providers |
| `orchestrator_*` | Employees: configuration, prompt, folders, transfer |
| `assistant_*` | Assistants |
| `gateway/` | The transport-neutral core |
| `orchestration/` | Runs, delegation, limits |
| `sandbox/` | Isolation profiles and providers |
| `marketplace/` | The entity catalog |
| `schedules/` | Schedules and the scheduler |
| `rag*.py` | Knowledge bases |
| `connectors.py`, `ssh_*`, `github_*`, `mcp_*` | Connections |
| `config.py`, `paths.py`, `defaults.py` | Configuration and paths |
| `crypto.py`, `auth.py`, `signing.py` | Encryption, access, signing |
| `i18n.py` | Localization |
| `updater*.py` | Updates |
| `statistics.py` | Token statistics |
| `personal_memory.py`, `memory_profile.py` | Memory |

## `dev_agent/`

| Module | Purpose |
| --- | --- |
| `agent_loop.py` | The agent's step loop |
| `universal_agent.py` | The universal executor |
| `tool_executor.py`, `tool_registry.py` | The tool dispatcher |
| `system_prompt.md` | The DevAgent system prompt |
| `task_state.py` | The task journal |
| `safe_writer.py`, `backup_manager.py` | File writing and backups |
| `sandbox_*.py` | Sandbox integration |
| `transcript.py` | Transcripts |
| `workspace_*.py` | Working-folder binding |

## `ui/`

| Path | Purpose |
| --- | --- |
| `app.py` | Navigation, the sidebar, page dispatch |
| `pages/` | One page - one module |
| `pages/orchestrator_*.py` | The chat and the employee settings |
| `components/` | Shared components |

## `server/`

| Path | Purpose |
| --- | --- |
| `app.py` | Application creation, lifecycle |
| `routes/` | Routes by group |
| `auth.py` | Bearer token checking |
| `schemas.py` | Request and response models |
| `errors.py` | The error envelope |
| `middleware.py` | Request id, logging, `Host` protection |
| `instance_lock.py` | The instance lock |

## `sagaai/`

| Path | Purpose |
| --- | --- |
| `cli.py` | Argument parsing and the command registry |
| `commands/` | One command - one module |
| `console.py` | Output formatting |
| `exit_codes.py` | Exit codes |

## `defaults/`

| Path | Contents |
| --- | --- |
| `orchestrators/` | Built-in employees with prompts and instructions |
| `assistants/` | Built-in assistants |
| `langs/` | Interface and manual localizations |
| `services/` | Model provider definitions |
| `connectors/mcp/` | MCP server presets |
| `skills/` | Built-in skills |
| `rag_bases/` | Built-in knowledge bases |
| `apps/AGENT.md` | A note for the new-projects folder |

## Placement rules

- A new interface page - a new module in `ui/pages/`.
- A new command - a new module in `sagaai/commands/` with the
  `SUMMARY`/`DESCRIPTION`/`register`/`execute` contract.
- A new route group - a new module in `server/routes/`.
- Business logic - in `core/`, not in `ui/` and not in `server/`.

## Related sections

- [Architecture](architecture.md)
- [Tests](testing.md)
- [PROJECT_MAP.md](../../../PROJECT_MAP.md)
