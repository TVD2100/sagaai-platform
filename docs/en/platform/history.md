---
type: Reference
language: en
title: Dialog history
description: A single list of all SagaAI dialogs - filters, search, deletion, opening a dialog.
tags: [history, threads, reference]
---

# Dialog history

[Русский](../../ru/platform/history.md) · [English](history.md) · [中文](../../cn/platform/history.md)

The **📜 History** page collects all dialogs in one place: assistant chats and
employee dialogs, including scheduled runs.

## Open

The **📜 History** button under the card of the active dialog in the sidebar.

## Page elements

| Element | What it does | Default value |
| --- | --- | --- |
| **Filter** | All / Assistants / Employees | All |
| **Choose an employee** | A second selector; appears only with the "Employees" filter | All employees |
| **Search dialogs...** | Searches by title and by message text | empty |
| **Total dialogs: N** | A counter of the found items | - |
| **Delete all** | Deletes all dialogs of the current filter | - |

## Search

The search covers not only titles but also the content of messages. This means
that a dialog can be found by a phrase you remember, even if the title is
different.

## Deletion

The **"Delete all"** button opens a confirmation:

> Are you sure you want to delete ALL dialogs?

The **"Yes, delete"** and **"Cancel"** buttons. Only dialogs of the current
filter are deleted - for example, with the "Employees" filter the assistant chats remain.

## Open a dialog

A click on a dialog card opens it: for an assistant - in the chat, for an
employee - in its working area with the working folder restored.

## Where dialogs are stored

Dialogs live in two databases:

| Database | What it contains |
| --- | --- |
| `sagaai.db` | Assistant dialogs |
| `devagent.db` | Employee dialogs |

Dialog files (attachments) and transcripts are in
`<DATA_DIR>/history/<thread_id>/`. Details are in the
[Data layout](../operations/data-layout.md) section.

## Related sections

- [Chat](chat.md)
- [Employees](orchestrators.md)
- [Backup](../operations/backup-restore.md)
