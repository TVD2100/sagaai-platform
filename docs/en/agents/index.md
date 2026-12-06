---
type: Reference
language: en
title: Agents
description: DevAgent, delegation to subagents, three memory stores and the task journal.
tags: [agents, devagent, delegation]
---

# Agents

[Русский](../../ru/agents/index.md) · [English](index.md) · [中文](../../cn/agents/index.md)

This section describes the built-in developer agent DevAgent and the mechanisms
that make autonomous work manageable: delegation, memory and the task journal.

## Pages

- [DevAgent](dev-agent.md) - what it is, how it works, approval modes.
- [DevAgent workflow](dev-agent-workflow.md) - from a task to a verified
  result: plan, edits, tests, report.
- [DevAgent tools](dev-agent-tools.md) - tool reference.
- [Delegation](delegation.md) - subagents, limits, background runs, questions
  to the parent.
- [Memory](memory.md) - three independent stores and why there are three.
- [Task journal](task-journal.md) - external memory of a multi-step task.

## Key idea

An autonomous agent without boundaries is a risk, not an opportunity. That is why
DevAgent is built around three constraints:

1. **Approval.** The plan is shown before any edits; autonomous mode is enabled
   explicitly.
2. **Reversibility.** Every file is backed up before a change; snapshots and a
   full rollback are available.
3. **Verification.** An edit is not considered done until linters and tests pass;
   the report lists exactly what was verified.

## Related sections

- [Employees](../platform/orchestrators.md) - the general orchestrator model.
- [Sandbox](../operations/sandbox.md) - how executable code is constrained.
- [Security](../operations/security.md) - the threat model in full.
