---
type: How-to
language: en
title: Chat
description: How to work with an assistant in SagaAI - sending messages, attachments, context control, tokens.
tags: [chat, assistants, how-to]
---

# Chat

[Русский](../../ru/platform/chat.md) · [English](chat.md) · [中文](../../cn/platform/chat.md)

The chat page is the primary way to talk to an **assistant**. An assistant does not call
tools: it answers a message and carries on the dialog.

## Open the chat

**ASSISTANTS** in the sidebar → the assistant's name. If no assistant is selected yet,
the page offers to pick one in the selector.

Above the input field a model card is shown: the service, the model and the temperature
(`🔧 service › model | T=0.7`), plus the number of context files, if there are
any.

## Send a message

1. Type the text into the **"Type a message…"** field.
2. Press **"Send"** (in an existing dialog the button is called
   **"Reply"**).
3. Wait for the answer: while the model is working, a processing indicator is shown.

Every completed answer has **📥 MD**, **📥 TXT**, **Copy MD** and
**Copy TXT** buttons - to download or copy the text.

## Attach a file

The **"Attach file"** button under the input field. Supported:
`txt, md, py, csv, pdf, docx, pptx, xlsx`.

What happens to the file:

- The content is extracted **on upload**, not on send.
- A badge `📎 <name> (<N> chars)` with an **✕** button appears under the field, which
  detaches the file.
- The text of the file is kept in the session state and goes out with the message.

**Limit.** A file whose text exceeds 500,000 tokens will not be uploaded:
a message appears with the actual token count and the maximum.

## Context control

Under the input field there is a token line:

```
Context: current N / total: M (in … / cache …% / out …)
```

It shows how much of the model window the current dialog occupies and
how the tokens are distributed: input, cache share, output.

If the dialog exceeds the context window, sending does not happen immediately:
a warning **"Context window exceeded"** appears with a
**"Send anyway"** button. This is a deliberate two-step action - a request that is
certain to be truncated cannot be sent by accident.

## New dialog

The **🔄 New dialog** button in the header resets the current dialog, keeping
the selected assistant. The old dialog stays in "History".

## Assistant settings from the chat

The **⚙️ Settings** button opens the assistant editing form without leaving
the chat page.

## Warnings

| Message | Cause |
| --- | --- |
| ⚠️ The saved provider is unavailable | The provider key is not set or the service was deleted |
| ⚠️ The saved model is unavailable | The model has disappeared from the provider catalogue |
| Enter a message | Empty send |
| File error | The file could not be parsed |
| No assistants yet | Create an assistant first |

## How the chat differs from a dialog with an employee

| | Assistant chat | Employee dialog |
| --- | --- | --- |
| Tools | No | Yes |
| Steps | One request - one answer | Many steps until the result |
| Project files | No | Yes, the working folder |
| Chat panel | No | Web search, protection, command confirmation |

The employee dialog is described in the [Employees](orchestrators.md) section.

## Related sections

- [Assistants](assistants.md) - how to create and configure an assistant.
- [Dialog history](history.md) - where to find past dialogs.
- [Model providers](../getting-started/providers.md) - keys and models.
