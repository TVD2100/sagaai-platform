---
type: Explanation
language: en
title: DevAgent workflow
description: How DevAgent takes a task from analysis to a verified result - stages, checks and the definition of done.
tags: [devagent, workflow, testing, explanation]
---

# DevAgent workflow

[Русский](../../ru/agents/dev-agent-workflow.md) · [English](dev-agent-workflow.md) · [中文](../../cn/agents/dev-agent-workflow.md)

This is a description of how DevAgent carries out a task. Understanding the
stages helps you set tasks so that the result is predictable.

## Stages

### 1. Analysis

For a non-trivial task (roughly 3+ files or an architectural decision) DevAgent
does not guess but investigates:

- launches 2-4 read-only subagents in parallel, each answering its own
  question: call sites, test anchors, data flow, risky branches;
- collects their reports and reads them as data;
- derives the design: module boundaries, invariants, what must not change.

A small local edit skips this step.

### 2. Plan

The plan is an ordered list of steps. Every step has a verification line:

```
### Шаг 1 - <название>
- проверка: <как именно этот шаг будет проверен>
```

The plan is shown to you and waits for approval (unless autonomous mode is
enabled).

### 3. Editing

For every step:

1. the change is applied;
2. the file is verified by reading it back;
3. **linters are run immediately** on the changed files;
4. then the targeted tests.

Linters come before tests deliberately: a style fix after green tests
invalidates the run.

### 4. Verification

The verification pipeline runs in tiers, and each next one is started only
after the previous one is green:

| Tier | What it checks |
| --- | --- |
| 0 | Linters on the changed files |
| 1 | Targeted tests of changed and new modules |
| 2 | A full regression of the whole suite |
| 3 | Scenario tests along user paths (for complex tasks) |
| 4 | Adversarial self-review: dead ends, wrong transitions, dead buttons |

If a tier fails - diagnose, fix and repeat from the failed tier.

### 5. Documentation

For an existing project, updating the documentation is a **standard step of the
plan**, not a separate request. Only the affected documents are updated.

For a new project the documentation is created in full.

### 6. Report

Exactly one final report: what changed and which checks passed, listing the
tiers. The report ends with a **"Documentation"** section - which files were
created or updated and why.

## Definition of done

"Done" is not "the code is written". It is:

- linters on the changed files are clean;
- the targeted tests are green;
- the regression is green;
- the scenario tests are green (for a complex task);
- the documentation is updated;
- the report lists exactly what was verified.

## What to do if a step fails

| Failure type | Reaction |
| --- | --- |
| A write tool did not work | The fallback chain, without stopping |
| An edit went to manual confirmation | Stop and wait |
| A conflict of requirements | Stop, report, continue after clarification |

Repeated tool failures are **not** a reason to stop: DevAgent moves on to the
next method. Stopping is reserved for manual confirmation and a conflict of
direction.

## Task series

If you approve a series ("do all four items one after another"), the approval
covers all the items. After the report on one item DevAgent opens the next one
without waiting for a new confirmation.

## Related sections

- [DevAgent](dev-agent.md)
- [Tools](dev-agent-tools.md)
- [Tests](../development/testing.md)
