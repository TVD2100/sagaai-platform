---
type: Explanation
language: en
title: Memory
description: The three independent memory stores of SagaAI - personal memory, the role's working folder and the task journal; why there are three and how the agent accesses them.
tags: [memory, agents, explanation]
---

# Memory

[Русский](../../ru/agents/memory.md) · [English](memory.md) · [中文](../../cn/agents/memory.md)

SagaAI agents have **three different** memory stores. They do not overlap, and
this is deliberate: each has its own lifetime, its own scope and its own access
path.

## Comparison

| | Personal memory | The role's working folder | Task journal |
| --- | --- | --- | --- |
| What it stores | How to work with you | The content of the work | The plan of one task |
| Lifetime | Permanent | Permanent | One task |
| Where it lives | `DATA_DIR/personal/` | `DATA_DIR/agents_data/<slug>/` | `<history>/<thread_id>/task_states/` |
| Who sees it | All employees (the shared card) + own notes | Only this role | Only this dialog |
| Export | Not exported | Not exported | Part of the dialog history |
| Tools | `get_personal_memory`, `set_personal_memory` | `memory_read`, `memory_append`, `memory_search` | `task_state_*` |

## 1. Personal memory

Stores notes about **how** to work with you: agreements, preferences, where your
files live, which projects are active. It exists so that a new dialog does not
start with explaining the same thing again.

### Scopes

| Scope | File | Who writes |
| --- | --- | --- |
| Owner card | `personal/user.md` | Any employee, `append` only |
| Employee notes | `personal/orchestrators/<slug>.md` | This employee |
| Project notes | `personal/projects/<hash>.md` | Any employee |
| Connector notes | `connectors/<id>/memory.md` | The employee working with the connector |

### Rules

- **The owner card is shared.** Anyone can extend it (`mode='append'`), while a
  full rewrite is rejected until the record passes the
  `overwrite_owner_profile` flag - it is set only at your explicit request.
- **Employee notes are not injected into the prompt.** It reads them with a tool
  when they are needed.
- **Credentials are rejected.** Text that looks like a token or a key is not
  written, and the error message does not repeat the fragment it found.
- **Writes are atomic and versioned.** The previous version goes to
  `personal/.backups/` with limited rotation.
- **When an employee is deleted, its memory is archived**, not erased.

### When an employee writes

The "when to write" rule is always delivered in the system prompt, even while
there are no notes yet:

- after a correction from you;
- after a decision that matters next time;
- after a discovered limitation.

One-off details and anything already visible in the prompt are not written.

## 2. The role's working folder

Stores the **content** of the work: registries, case cards, decision journals,
extracts. These are ordinary files that outlive a single dialog.

### Where it is located

By default, the central folder of the installation:

```
DATA_DIR/agents_data/<slug>/
```

The folder belongs to the installation, so the same role sees the same memory in
any project and does not lose data when the working folder changes.

### Override

| `MEMORY_DIR` value | What it means |
| --- | --- |
| (empty) | The central folder of the installation |
| `central:<subpath>` | A shared folder inside the installation |
| `workspace:<subpath>` | A folder inside the current project - travels with it |

A role whose materials must travel with the project states this explicitly.

### Access

The agent addresses the folder with the `memory:` prefix (`memory:registry.md`)
or with an absolute path. This works even before a project is selected.

### Levels

Working memory can be declared as levels with a reading policy:

| Policy | Meaning |
| --- | --- |
| `always` | Read automatically, but no more than the declared line limit |
| `on_demand` | Read with a tool on request |
| `search` | Not read in full; search only |

Tools: `memory_status`, `memory_read`, `memory_append`, `memory_search`,
`memory_rotate`.

Writing is done with **one call** of `memory_append` - without a "read, modify,
write" cycle. Records are not deleted: a correction is a new record with a date
and a reason.

## 3. Task journal

The external memory of **one** task: the goal, the plan, the progress, the facts
for the next step, open questions.

It is needed when the dialog is long and part of the history falls out of
context.

Details: [Task journal](task-journal.md).

## Why there are three and not one

| The temptation to merge | Why it is not allowed |
| --- | --- |
| Keep everything in personal memory | The content of the work would mix with the rules and grow until unreadable |
| Keep everything in the working folder | The "how to work" rules would have to be copied into every project |
| Keep the plan in the working folder | The plan is needed only by this dialog and must not outlive the task |

Separating by lifetime and scope makes every store predictable: you always know
what to look for where and what will carry over into the next dialog.

## Related sections

- [DevAgent](dev-agent.md)
- [Task journal](task-journal.md)
- [Employees](../platform/orchestrators.md)
