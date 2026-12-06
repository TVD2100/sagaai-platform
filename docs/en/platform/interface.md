---
type: Reference
language: en
title: Interface and navigation
description: The structure of the SagaAI sidebar, the interface languages, the appearance themes and where the pages live.
tags: [ui, navigation, reference]
---

# Interface and navigation

[Русский](../../ru/platform/interface.md) · [English](interface.md) · [中文](../../cn/platform/interface.md)

The interface is a Streamlit application opened in a browser. All work happens
on a single page: the sidebar on the left and the working area on the right.

## Sidebar

The menu is assembled from blocks. The order and composition:

| Block | What it contains |
| --- | --- |
| **EMPLOYEES** | The list of employees; the first five are always visible, the rest are in a collapsed "All (N)" block |
| **ASSISTANTS** | The list of assistants; the same collapsing rules |
| **MARKETPLACE** | Five sub-sections: employees, assistants, skills, knowledge bases, connectors |
| **SETTINGS** | Three permanent items (Providers, Connectors, Updates) and "More (8)" |

### List collapsing rules

- The first five items are always visible.
- The rest are hidden in the **"All (N)"** block.
- Search over the list appears only when there are more than five items.
- Employees are ordered by the time of their last dialog: new and recently
  used ones on top.

### What is hidden in "More (8)"

Rare pages are gathered under one item so as not to take up space in every
session. Among them: access, statistics, schedules, knowledge storage,
the skills library, about and other service pages.

## Permanent elements

| Element | Where | What it does |
| --- | --- | --- |
| **📜 History** | Under the card of the active dialog | Opens the list of all dialogs |
| **🔄 New dialog** | In the header of the assistant chat | Resets the current dialog, keeping the assistant |
| Language switcher | Bottom of the sidebar | Russian / English / 中文 |
| Theme switcher | Bottom of the sidebar | Light / dark / system |
| Version card | At the bottom | Shows the platform version |

## Languages

The interface is translated into three languages: Russian, English and Chinese
(simplified). The language is switched in the sidebar and is preserved between sessions.

The translations live in `defaults/langs/*.json`. If a translation key is missing, the interface
shows the English text - this is normal behaviour, not an error.

Separately from the interface language there is the *user guide* language on
the "About" page: it comes from `defaults/langs/<lang>_guide.md`.

## Themes

Three options: light, dark and system (follows the OS setting). The theme
is preserved between sessions.

## Pages

The full list of page identifiers:

| Page | Channel |
| --- | --- |
| `welcome` | SETTINGS → About |
| `run` | ASSISTANTS → any assistant |
| `history` | The 📜 History button |
| `skills` | ASSISTANTS (manager) |
| `skills_library` | SETTINGS → skills library |
| `marketplace` | MARKETPLACE |
| `storage` | SETTINGS → knowledge storage |
| `schedules` | SETTINGS → schedules |
| `connectors` | SETTINGS → connectors |
| `stats` | SETTINGS → statistics |
| `orchestrators` | EMPLOYEES (manager) |
| `orchestrator:<slug>` | EMPLOYEES → a specific employee |
| `orchestrator_settings:<slug>` | Employee settings |
| `updates` | SETTINGS → updates |
| `access` | SETTINGS → access |
| `settings` | SETTINGS → providers |

On an unknown value the page falls back to the DevAgent chat - this is protection against
broken links, not an error.

## Save messages

Save confirmations are not shown instantly: they are queued and
shown after the page is re-rendered. This means the "Saved" message
appears next to the section you were editing instead of disappearing.

## Related sections

- [Chat](chat.md)
- [Employees](orchestrators.md)
- [Assistants](assistants.md)
