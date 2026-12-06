---
type: Reference
language: en
title: Task journal
description: The external memory of a DevAgent multi-step task - structure, fields, maintenance rules and archiving.
tags: [task-journal, devagent, reference]
---

# Task journal

[Русский](../../ru/agents/task-journal.md) · [English](task-journal.md) · [中文](../../cn/agents/task-journal.md)

The journal is a file in which a multi-step task describes itself: the goal, the
plan, the progress, the facts for the next step and open questions.

## Why

In a long dialog part of the history inevitably falls out of the model's context.
Without an external record the agent loses the thread: it repeats closed steps,
forgets decisions, asks again about things already answered.

The journal solves this: it is cheap to read and contains exactly what is needed
to continue.

## When it is created

The journal is needed when the following conditions hold **at the same time**:

- the work requires 3+ steps **or** touches 3+ files/modules;
- the result is assembled from several findings, so an interrupted dialog would
  lose the plan, the decisions or the state handover.

The journal is **not** created when:

- the request is informational - the answer is the result;
- the change is a single step;
- the work finishes in one or two tool calls.

In those cases the result is recorded in long-term memory, and a journal would be
superfluous duplication.

## Where it lives

```
<history>/<thread_id>/task_states/TASK_STATE__<thread_id>.md
```

The file belongs to the **dialog**, not to the project: when the working folder
changes, the journal stays the same.

Next to it a task folder `task_NN/` is allocated for the task's working files
(`problem.md`, `analysis.md`, decisions, reproductions). This is not a temporary
directory: the files are kept after the task finishes and go into the archive
together with it.

## Structure

| Section | Contents |
| --- | --- |
| Task | The overall goal in one paragraph |
| Architecture | The approach, the boundaries, what must not change |
| Plan | Ordered steps with verifications |
| Progress | A checklist: `[x]` done, `[~]` in progress, `[ ]` pending |
| Handoff | The facts the next step needs |
| Analysis | Reasoning and problem notes |
| Requests | Open questions to the user and their outcome |

### Plan format

```
### Шаг 1 - <название>
- проверка: <как именно этот шаг будет проверен>
```

Every independent step has a verification line. Without it a step is not
considered self-contained.

## Maintenance rules

### Before a step

The step is marked `in_progress`, then the work is done.

### After a step

The step is marked `done` **only** if the verification has actually passed.
Together with the status the following are recorded:

| Field | What it contains |
| --- | --- |
| `verification` | The exact command and its result |
| `result` | What changed |
| `context` | What the next step needs to know |

A step marked `done` without a verification line remains in the archive as
unproven - this is a deliberate rule, not an oversight.

### Before fighting a problem

On an error, a conflict or an unclear requirement, the problem is written down
first: a note in the task folder's `problem.md` plus an entry in the "Requests"
section if a user decision is needed. Only after that does the investigation
start.

### Completion

After the final report the task is closed: the active task goes into the **Task
History** section. The journal file is never deleted - a new task in the same
dialog is appended to the same file.

## What goes into the archive

When a task is closed, the following stay in the history:

- the plan text;
- the path to the task folder;
- the verification line of every step;
- the final report.

That is why the archive reads on its own: you can see what was planned and how
every step was proven.

## Restoring state

After every request, a block with the current task state and the freshest facts
is added to the context automatically. If the dialog was truncated, the state is
restored by reading the journal compactly - without the full history.

## Related sections

- [DevAgent](dev-agent.md)
- [Workflow](dev-agent-workflow.md)
- [Memory](memory.md)
