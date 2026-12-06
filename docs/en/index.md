---
okf_version: "0.3"
type: Reference
language: en
title: SagaAI Documentation
description: The complete technical guide to the SagaAI platform - from installation to its internal design.
license: PolyForm-Noncommercial-1.0.0
tags: [sagaai, documentation, index]
---

# SagaAI Documentation

[Русский](../ru/index.md) · [English](index.md) · [中文](../cn/index.md)

This directory is the complete guide to the SagaAI platform: how to install it,
how to use each subsystem, how it is built inside, and what to do when
something goes wrong.

The documentation is organised in the **Open Knowledge Format**: one file - one topic,
every directory starts with `index.md`, and the links between topics are ordinary
Markdown links. The format is tool-agnostic: the files can be read on GitHub,
in any editor and by any agent.

## Where to start

| If you... | Start with |
| --- | --- |
| Have never run SagaAI | [Installation](getting-started/installation.md), then [First run](getting-started/first-run.md) |
| Want to understand what the platform can do | [Platform overview](platform/index.md) |
| Are building a team of AI employees | [Employees](platform/orchestrators.md) |
| Work with DevAgent on code | [DevAgent](agents/dev-agent.md) |
| Connect the platform to your own system | [HTTP API](api/http-api.md) or [Console](api/cli.md) |
| Administer an installation | [Configuration](operations/configuration.md), [Security](operations/security.md) |
| Develop the platform itself | [Architecture](development/architecture.md), [Tests](development/testing.md) |

## Sections

### [Getting started](getting-started/index.md)
Installation, the first run, the first employee, model provider setup.

### [Platform](platform/index.md)
User-facing subsystems: chat, assistants, employees, schedules, marketplace,
statistics, interface.

### [Agents](agents/index.md)
DevAgent: how it plans, edits code, tests; delegation to subagents;
three memory stores; task journal.

### [Knowledge](knowledge/index.md)
Knowledge bases (RAG), the skills library, document content extraction.

### [Integrations](integrations/index.md)
External service connectors: MCP, SSH/SFTP, GitHub REST.

### [API and console](api/index.md)
HTTP API v1 (17 routes), authentication, error codes, the `sagaai`
console command.

### [Operations](operations/index.md)
Configuration, data layout, backups, updates, security,
sandbox, troubleshooting.

### [Development](development/index.md)
Architecture, code layout, tests, continuous integration, release.

## Conventions of this guide

- **Commands** are given for a POSIX shell. On Windows use PowerShell;
  the environment variable syntax differs (`$env:NAME = "value"`).
- **Paths** are relative to the root of the repository copy.
- **`DATA_DIR`** - the platform data directory. By default it is the installation root;
  see [Data layout](operations/data-layout.md) for details.
- **The documentation version** matches the platform version in `core/version.py`.
- **An "employee"** is an orchestrator (`orchestrator`): an autonomous agent with a role.
  **An "assistant"** is an `assistant`: a chat profile without a tool loop.

## Related documents in the repository root

- [README.md](../../README.md) - a brief showcase of the project.
- [ARCHITECTURE.md](../../ARCHITECTURE.md) - a detailed description of the architecture.
- [AGENT.md](../../AGENT.md) - conventions and constraints for developer agents.
- [SECURITY.md](../../SECURITY.md) - security policy and vulnerability reporting procedure.
- [PROJECT_MAP.md](../../PROJECT_MAP.md) - the project file map.
