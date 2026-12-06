---
type: Tutorial
language: en
title: First run
description: What happens during a cold start of SagaAI, what a new user sees and which steps to go through before the first working dialog.
tags: [tutorial, first-run, onboarding]
---

# First run

[Русский](../../ru/getting-started/first-run.md) · [English](first-run.md) · [中文](../../cn/getting-started/first-run.md)

This is a step-by-step introduction. Follow the steps in order - by the end you will have
a working employee that answers a task.

## Step 1. Start the interface

From the root of the copy:

```bash
streamlit run app.py
```

Open <http://localhost:8501>.

## Step 2. Understand what happened at startup

The platform performed a cold start. Here is what it did, in this order:

1. Applied pending updates, if any had been downloaded earlier.
2. Resumed interrupted marketplace installations.
3. Applied schema migrations of both databases.
4. Created the data directories if they were missing.
5. Started the schedule scheduler.
6. Opened the interface.

Then the platform checked the dependencies. If something is missing, you will see
a warning with a `pip install …` hint.

## Step 3. Configure a model provider

Without an API key no assistant will answer. Open:

**Settings → Providers** (in the sidebar, the **SETTINGS** block).

Each provider has key fields. Configuring one is enough - for example
DeepSeek. The values are stored in the database in encrypted form.

An alternative without the interface is environment variables:

```bash
export SAGAAI_DEEPSEEK_KEY="sk-…"
```

The variable name is built as `SAGAAI_<SERVICE>_KEY`, where `<SERVICE>` is the
service key in uppercase. A value from the form takes precedence over the environment
variable.

In detail: [Model providers](providers.md).

## Step 4. Open the "About" page

On the first start the **🏠 About** page opens. It has four
"Where to start" cards, each leading to the relevant page:

| Card | Leads to |
| --- | --- |
| ⚙️ LLM setup | the "Settings" page |
| 🔧 DevAgent setup | the settings of the built-in employee |
| 🧩 Assistants | the assistant manager |
| 👥 Employees | the list of employees |

Below is the full user guide in the selected interface language.

## Step 5. Create your first employee

Choose the **👥 Employees** card - the list opens. Press the create
button, set a name and a role, choose a model. The built-in **Employee Creator**
can assemble an employee from a natural-language description.

In detail: [First employee](first-employee.md).

## Step 6. Set the first task

Open the employee in the sidebar, type the task into the input field and send it.
The employee works in steps: every step is visible in the feed, tool calls
are expandable.

## What next

| I want to | Go to |
| --- | --- |
| Understand the difference between an assistant and an employee | [Assistants](../platform/assistants.md), [Employees](../platform/orchestrators.md) |
| Give the agent access to my documents | [Knowledge bases](../knowledge/rag.md) |
| Work on code | [DevAgent](../agents/dev-agent.md) |
| Run tasks on a schedule | [Schedules](../platform/schedules.md) |
| Restrict access to the interface | [Security](../operations/security.md) |
| Embed the platform into my own system | [HTTP API](../api/http-api.md) |

## First-run FAQ

**The employee list is empty.** The installation was not done in `-e` mode, or
the `defaults/` directory is unavailable. Reinstall: `pip install -e .`.

**The employee answers with a provider error.** The API key is missing or wrong.
Check it on the "Providers" page; details are in the
[Troubleshooting](../operations/troubleshooting.md) section.

**The interface asks for a password.** Someone enabled password protection on the
"Access" page. The password can be reset through the `SAGAAI_AUTH_PASSWORD` variable or
by turning the switch off in the database.

## Related sections

- [Installation](installation.md)
- [Model providers](providers.md)
- [Interface and navigation](../platform/interface.md)
