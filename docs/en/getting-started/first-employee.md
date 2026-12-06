---
type: Tutorial
language: en
title: First employee
description: How to create an orchestrator, choose a model and give the first task in SagaAI.
tags: [tutorial, orchestrators, onboarding]
---

# First employee

[Русский](../../ru/getting-started/first-employee.md) · [English](first-employee.md) · [中文](../../cn/getting-started/first-employee.md)

An **employee** (in the code - `orchestrator`) is an autonomous AI agent with a role,
its own system prompt, a set of tools and the right to work in steps.
Unlike an assistant, an employee does not merely answer: it performs a chain of
actions and can call tools.

## What you will need

- A configured provider: [Model providers](providers.md).
- An understanding of the task the employee has to perform.

## Step 1. Open the list of employees

In the sidebar, the **EMPLOYEES** block, choose the employee management item
(or the **👥 To employees** card on the "About" page).

The list already contains built-in employees, among them **DevAgent** - it cannot
be deleted.

## Step 2. Create an employee

Press the create button. A form opens with the fields:

| Field | What it sets |
| --- | --- |
| Name | How the employee is called in the interface and in the sidebar |
| Description | A brief statement of the role's purpose |
| System prompt | The main instruction: who it is, what it does, how it answers |
| Model | The main model for all steps |
| Tools | Which actions are allowed |
| Instructions | Attachable sets of rules |
| Skills | Packages of instructions and scripts |
| Knowledge bases | Which RAG bases are accessible |
| Connections | Which connectors are allowed |

Filling in the name, the prompt and the model is enough - the rest can be added later.

### An option without manual configuration

The built-in **Employee Creator** runs a short questionnaire and creates an employee
from a natural-language description. This is faster than writing a prompt by hand and
produces a correct structure.

## Step 3. Choose a model

In the model settings only the **"Models available to orchestrators"** list is shown -
the ones that reliably pass the tool loop. The list is edited on the
"Providers" page; a saved model that has dropped out of the list remains with a
warning instead of being silently substituted.

If the model you need is not in the list, its work with tools has not been confirmed.
This is a deliberate limitation, not a defect.

## Step 4. Give the first task

Open the employee in the sidebar. At the bottom there is an input field. Write the task
concretely: what to do, on what, and which result counts as done.

```
Собери сводку по трём последним файлам в папке отчётов и сохрани её в
summary.md с разделами «Итоги», «Риски», «Дальнейшие шаги».
```

The employee:

1. will draw up a plan;
2. will start carrying out the steps;
3. will show tool calls in expandable blocks;
4. will return the result.

## Step 5. Check the result

- The chat feed shows every step and its result.
- The **📥 MD / 📥 TXT / Copy MD / Copy TXT** buttons appear on completed
  text answers.
- All employee dialogs land in **📜 History**.

## What can be configured next

| Capability | Section |
| --- | --- |
| Limit steps, time and the token budget | [Employees](../platform/orchestrators.md) |
| Allow delegation to subagents | [Delegation](../agents/delegation.md) |
| Grant access to knowledge bases | [Knowledge bases](../knowledge/rag.md) |
| Connect external services | [Connectors](../integrations/connectors.md) |
| Configure code isolation | [Sandbox](../operations/sandbox.md) |
| Run on a schedule | [Schedules](../platform/schedules.md) |

## Related sections

- [Employees](../platform/orchestrators.md) - the full description of the subsystem.
- [Assistants](../platform/assistants.md) - if you just need a chat without tools.
- [DevAgent](../agents/dev-agent.md) - the built-in developer employee.
