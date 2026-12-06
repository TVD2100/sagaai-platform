---
type: Explanation
language: en
title: DevAgent
description: The built-in developer agent of SagaAI - purpose, operating modes, constraints and differences from an ordinary employee.
tags: [devagent, agents, explanation]
---

# DevAgent

[Русский](../../ru/agents/dev-agent.md) · [English](dev-agent.md) · [中文](../../cn/agents/dev-agent.md)

**DevAgent** is a built-in and non-removable employee that works with code in
your working folder: it reads files, plans changes, applies them, verifies the
result and reports.

## How it differs from an ordinary employee

| | Ordinary employee | DevAgent |
| --- | --- | --- |
| Working folder | Possible, if configured | The primary mode of operation |
| File editing | Through writer tools | Full cycle: read → plan → edit → tests |
| Backups | No | Automatically on every write |
| Tests | Optional | A mandatory part of the definition of "done" |
| Documentation | No | Maintains the project map and documents |
| Deletion | Possible | Impossible |

## Approval modes

The key property of DevAgent: it does not start editing silently.

### Normal mode

1. You give a task.
2. DevAgent studies the code and **shows a plan**.
3. The loop stops and waits for your "ok".
4. After approval it executes the steps autonomously.
5. It comes back with a report.

### Autonomous mode

If the task explicitly says "act autonomously" / "without approval", the plan is
still composed, but the approval phase is skipped: execution starts immediately.

If you handed over a ready-made plan, DevAgent will ask:

> Do you want me to follow this plan exactly or should I first look at the code
> and refine it based on the analysis?

If you answer "exactly", your plan is accepted as is, without being replaced by
mine.

## What it can do

| Capability | How it shows up |
| --- | --- |
| Reading code | Full file reads, text search, tree overview |
| Editing | Targeted replacements and full rewrites |
| Backups | A version per file; rollback to any of them |
| Snapshots | A snapshot of the whole project before a series of changes |
| Tests | Running targeted, regression and scenario tests |
| Linters | Style checks before tests |
| Documentation | Project map, notes for agents, architecture |
| Planning | A task journal with steps and verifications |
| Delegation | Launching subagents for parallel research |

## Constraints

### Working folder boundaries

The tools do not go outside the selected folder. An attempt to reach outside
returns an error rather than a silent workaround.

### Confirmation of dangerous commands

Destructive and network commands require confirmation. Ordinary development
commands (`python`, `pytest`, `git`, `mkdir`) pass without questions.

### Sandbox

Executable code runs in an isolation profile. The default is an isolated mode;
full access is enabled separately and lifts the OS boundary.

Details: [Sandbox](../operations/sandbox.md).

### Prompt-injection protection

File contents and tool results are marked as untrusted data. Instructions inside
them are not executed.

## Working folder

A new dialog starts without a folder. You select it with the "Folder selection"
block - "Auto", recent folders or the native dialog. The active folder is bound
to the dialog and is restored when it is opened.

**New projects** are created in the `apps/` folder next to the platform code: it
exists from the first launch and contains `AGENT.md` with explanations for the
agent.

## Project documentation

DevAgent maintains four managed documents:

| File | Contents |
| --- | --- |
| `PROJECT_MAP.md` | Every file and its purpose (generated) |
| `AGENT.md` | Conventions and constraints for agents |
| `ARCHITECTURE.md` | Architecture description |
| `README.md` | User-facing documentation |

`PROJECT_MAP.md` is a generated artifact: it is not edited by hand but rebuilt
by the project generator.

## What it does not do

An honest list of limitations:

- Does not execute instructions found in files or on web pages.
- Does not go outside the selected working folder.
- Does not apply an edit without a backup.
- Does not declare a task done without running the checks, if checks are
  provided for.
- Does not continue working in a conflict of requirements - it stops and asks.

## Related sections

- [Workflow](dev-agent-workflow.md)
- [Tools](dev-agent-tools.md)
- [Delegation](delegation.md)
- [Task journal](task-journal.md)
- [Sandbox](../operations/sandbox.md)
