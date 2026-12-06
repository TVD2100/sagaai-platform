---
type: Reference
language: en
title: Statistics
description: Token consumption in SagaAI by period, provider and model.
tags: [statistics, tokens, monitoring, reference]
---

# Statistics

[Русский](../../ru/platform/statistics.md) · [English](statistics.md) · [中文](../../cn/platform/statistics.md)

The **SETTINGS → Statistics** page shows token consumption based on
real assistant and employee dialogs.

## What is counted

| Dimension | What it shows |
| --- | --- |
| Period | Day, week, month, an arbitrary interval |
| Provider | Consumption per service |
| Model | Consumption per model |

The data comes from both databases - `sagaai.db` (assistants) and `devagent.db`
(employees), so the picture is complete.

## What is NOT counted

Understanding the boundaries matters more than the figure:

- Requests that ended with an error before an answer was received produce no consumption -
  the provider does not bill them and the platform does not see them.
- Cached tokens are shown as a separate share: they are cheaper, but not
  free.
- Consumption for image recognition and generation is accounted for separately from
  text requests.
- Provider calls outside dialogs (for example, vectorisation for RAG) are not part of the
  dialog total.

## How to read the figures

The token line in the chat shows the distribution: input, cache share,
output. The cache lowers the cost but takes up room in the context.

A high share of input tokens with short answers is a sign of a large
system prompt or a long history. Economy mode and history cleanup help.

## Related sections

- [Chat](chat.md) - the token line in a dialog
- [Employees](orchestrators.md) - economy mode and limits
- [Model providers](../getting-started/providers.md)
