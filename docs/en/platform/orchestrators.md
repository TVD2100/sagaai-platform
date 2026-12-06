---
type: Reference
language: en
title: Employees
description: What an orchestrator is in SagaAI, what it consists of, which limits apply and how it performs a task.
tags: [orchestrators, employees, agents, reference]
---

# Employees

[Русский](../../ru/platform/orchestrators.md) · [English](orchestrators.md) · [中文](../../cn/platform/orchestrators.md)

An **employee** (`orchestrator`) is an autonomous AI agent with a role. It receives
a task, draws up a plan, performs the steps, calls tools and returns the
result. Every step is visible in the chat feed.

## What an employee consists of

| Component | What it sets |
| --- | --- |
| System prompt | The role, the rules, the working style |
| Main model | The model for all steps of the loop |
| Economy mode | A compact context for long dialogs |
| Tools | What the agent can do at all |
| Instructions | Attachable sets of rules by task type |
| Functions | Its own Python functions |
| Skills | Packages of instructions and scripts |
| Knowledge bases | Which RAG bases are available |
| Connections | Which connectors are allowed |
| Limits | Steps, time, token budget |
| Delegation | To whom subtasks may be passed |
| System access | The sandbox profile and command confirmation |

## Settings tabs

| Tab | Contents |
| --- | --- |
| Prompt | The system prompt, a button to reset to the shipped one |
| Models | The main model, image recognition and generation, page loading |
| Tools | Enabling and disabling system tools |
| Functions | The agent's own functions |
| Instructions | Attachable instructions |
| Skills | Enabled skills |
| Delegation | Subagent rights and limits |
| Access | The sandbox profile, command confirmation, full access |
| Economy mode | Compact context settings |

Prompt edits of a built-in employee survive a restart; the shipped prompt can be
restored with the reset button.

## How an employee performs a task

1. **Receives the task.** The user's message enters the dialog.
2. **Draws up a plan** - a sequence of steps.
3. **Performs a step.** The model returns either text or a tool call.
4. **Receives the tool result** and decides what to do next.
5. Repeats steps 3-4 until done.
6. **Returns the result.**

Every action is visible in the feed: a tool call, its arguments and the result
are expanded in a separate block.

## Limits

| Limit | Default value | Where it changes |
| --- | --- | --- |
| Steps per dialog | 1000 | The employee card |
| Time per dialog | 3600 s | Request / settings |
| Token budget | 2,000,000 | Request / settings |
| Delegation depth | 1 level | The "Delegation" tab |
| Concurrent subagent runs | 5 | The "Delegation" tab |
| Runs per tree | 64 | The "Delegation" tab |

The step ceiling is deliberately higher than real work: a long run should be
cut off by the time budget, not by the counter.

## The employee chat panel

Above the input field there are toggles:

| Element | What it does |
| --- | --- |
| Web search | Allows the `web_search` tool |
| Prompt-injection protection | Sanitisation of untrusted content |
| Command confirmation | Ask before dangerous operations |
| Access indicator | Shows the active sandbox profile |

**Access and confirmation are independent.** The first decides what the code can
reach; the second - whether to ask for permission. Removing one does not remove the other.

## Working folder

An employee can work with a project on disk. The active folder is bound to
the dialog and is restored when it is opened. The "Folder selection" block offers:

- **Auto** - choose the folder when sending a message;
- up to 10 recent folders;
- the native folder picker of the computer.

The selected folder is applied automatically on send, after which the selector
returns to "Auto", and the active path is visible under the field.

A new dialog starts without a folder - "no folder selected". This is protection: the agent must not
inherit someone else's project.

## History and export

Employee dialogs land in the shared **📜 History**. Completed text
answers have a **📥 MD / 📥 TXT / Copy MD / Copy TXT** panel.

## Built-in employees

| Employee | Purpose |
| --- | --- |
| **DevAgent** | The developer agent; cannot be deleted |
| **Universal-Agent** | The default executor for delegation |
| **Task Scout** | Finds tasks across working folders and dialogs |
| **Ya-Agent** | An additional built-in employee |

The right of the built-in Universal-Agent lives in a separate flag: it is available by
default and is removed with a separate checkbox, without rewriting the general list
of employees.

## Where an employee is stored on disk

```
<DATA_DIR>/orchestrators/<slug>/
├── orchestrator.json      # конфигурация
├── system_prompt.md       # системный промпт
├── instructions/<id>.md   # инструкции
└── functions/<name>.py    # собственные функции
```

The folder is the source of truth; the database is synchronised with it.

## Related sections

- [First employee](../getting-started/first-employee.md) - step-by-step creation.
- [DevAgent](../agents/dev-agent.md) - the built-in developer agent.
- [Delegation](../agents/delegation.md) - subagents and limits.
- [Sandbox](../operations/sandbox.md) - code isolation.
- [Schedules](schedules.md) - running without human involvement.
