---
type: Reference
language: en
title: Getting started
description: Installing SagaAI, the first run, the first employee and model provider setup.
tags: [getting-started, installation]
---

# Getting started

[Русский](../../ru/getting-started/index.md) · [English](index.md) · [中文](../../cn/getting-started/index.md)

This section takes you from an empty machine to a working employee that
answers tasks. Read it in order.

## Pages

- [Installation](installation.md) - requirements, installing dependencies, starting
the interface, installing the console command, verifying that it works.
- [First run](first-run.md) - what happens at startup, what a new
user sees and which steps to go through.
- [First employee](first-employee.md) - creating an orchestrator, choosing a model,
the first task.
- [Model providers](providers.md) - API keys, choosing models, image recognition
and generation models, web search.

## The shortest path

If you are already familiar with Python projects, the whole path consists of four commands:

```bash
git clone https://github.com/TVD2100/sagaai-platform SagaAI
cd SagaAI
pip install -r requirements.lock
streamlit run app.py
```

After that, open <http://localhost:8501>, set a provider API key on
the "Settings" page and create your first employee.

## What you will need

- Python 3.12 or newer.
- An API key of at least one supported model provider.
- A free port 8501 for the interface (and 8765 if you plan to use the HTTP API).

## Next steps

After the first run, continue with the [Platform](../platform/index.md) section
to understand which subsystems you need.
