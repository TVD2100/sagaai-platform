---
type: Reference
language: en
title: Platform
description: The user-facing subsystems of SagaAI - chat, assistants, employees, schedules, marketplace, statistics, interface.
tags: [platform, ui, overview]
---

# Platform

[Русский](../../ru/platform/index.md) · [English](index.md) · [中文](../../cn/platform/index.md)

This section describes what the user works with every day. Each
page answers two questions: what it is and how to use it.

## Core concepts

SagaAI has two kinds of AI entities, and their difference is the first thing to
understand:

| | Assistant (`assistant`) | Employee (`orchestrator`) |
| --- | --- | --- |
| What it does | Answers messages | Performs a task in steps |
| Tools | No | Yes, and they are configurable |
| Agent loop | One request | Many steps until the result |
| Files | Its own attachments | The project working folder |
| Delegation | No | Can launch others |
| Suited for | Texts, translations, document analysis | Multi-step work tasks |

Both kinds are created, edited and deleted in the interface, both
land in the shared "History", both consume tokens, which are visible in
"Statistics".

## Pages

- [Interface and navigation](interface.md) - sidebar structure, themes, languages,
  interface hot spots.
- [Chat](chat.md) - working with an assistant: sending, files, context, tokens.
- [Assistants](assistants.md) - creating and configuring chat profiles.
- [Employees](orchestrators.md) - creating and configuring autonomous agents.
- [Schedules](schedules.md) - running tasks on time without human involvement.
- [Marketplace](marketplace.md) - a catalogue of ready-made entities.
- [Statistics](statistics.md) - token consumption by period and model.
- [Dialog history](history.md) - a single list of all dialogs.

## Not in this section

| Topic | Where |
| --- | --- |
| DevAgent and subagents | [Agents](../agents/index.md) |
| Knowledge bases and skills | [Knowledge](../knowledge/index.md) |
| Connectors | [Integrations](../integrations/index.md) |
| Settings, security, sandbox | [Operations](../operations/index.md) |
