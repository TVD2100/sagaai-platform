---
type: Reference
language: en
title: Assistants
description: What an assistant is in SagaAI, how to create one, which fields it has and how Assistant Creator works.
tags: [assistants, profiles, reference]
---

# Assistants

[Русский](../../ru/platform/assistants.md) · [English](assistants.md) · [中文](../../cn/platform/assistants.md)

An **assistant** (`assistant`) is a chat profile: a system prompt, a model,
a temperature and attached files. An assistant does not call tools and does not
perform steps: one request - one answer.

## When an assistant is better than an employee

| Situation | Assistant | Employee |
| --- | --- | --- |
| Texts, translations, editing | ✅ | ✅ |
| Document analysis | ✅ | ✅ |
| Answers according to a policy | ✅ | ✅ |
| Working with project files | ❌ | ✅ |
| Multi-step tasks with tools | ❌ | ✅ |
| Calling external services | ❌ | ✅ |
| Running on a schedule | ❌ | ✅ |

An assistant can be invoked from the chat directly or from an employee with the
`invoke_assistant` tool - one call without a tool loop.

## Where to look

The **ASSISTANTS** block in the sidebar → an assistant's name opens the chat. The assistant
management item opens the list with creation and editing.

## Assistant fields

| Field | What it sets | Required |
| --- | --- | --- |
| Name | The title in the interface | Yes |
| Description | A brief purpose | No |
| System prompt | The main instruction of the role | Yes |
| Service | The model provider | Yes |
| Model | The specific model | Yes |
| Temperature | The variability of answers | No (0.0 by default) |
| Tools | The set of available tools | No |
| Maximum tool calls | A limit per answer | No |
| Maximum tokens | A limit on the answer length | No |
| Reasoning effort | `reasoning_effort` for models that support it | No |
| Files | Attachments that go into the context | No |

## Assistant files

Files can be attached to an assistant: they go into the system context on
every request. This is convenient for policies, templates and reference material
of a small volume.

Files are stored in the assistant's folder next to the manifest and the prompt - that is,
they are part of the entity and are moved together with it on export.

For large document sets use
[knowledge bases](../knowledge/rag.md): they are indexed and searched by relevance
instead of being inserted whole.

## Assistant Creator

A built-in meta tool that generates a system prompt from a description of
the role. Instead of an empty field you describe the task in natural language, and
the Creator returns a structured prompt.

How it works:

1. Create an assistant.
2. Instead of filling in the prompt manually, choose Assistant Creator.
3. Describe the role and the expected behaviour.
4. Review the generated prompt and save.

## On-disk layout

An assistant is a folder:

```
<DATA_DIR>/assistants/<slug>/
├── manifest.json     # метаданные: имя, описание, модель, температура
├── prompt.md         # системный промпт
└── files/            # приложенные файлы
```

The folder is the source of truth: deleting the folder means deleting the assistant.

## Delegating to an assistant

An employee can call an assistant with the `invoke_assistant` tool. Who can delegate to
whom is set on the "Delegation" tab in the employee
settings. By default calls to assistants are closed until explicitly allowed.

In detail: [Delegation](../agents/delegation.md).

## Export and import

Employees and assistants are moved as a whole folder. The built-in ways are
exporting an entity in the interface and the
[marketplace](marketplace.md) for distribution.

## Related sections

- [Chat](chat.md) - how to talk to an assistant.
- [Employees](orchestrators.md) - autonomous agents.
- [Knowledge bases](../knowledge/rag.md) - large document sets.
- [Marketplace](marketplace.md) - ready-made assistants.
