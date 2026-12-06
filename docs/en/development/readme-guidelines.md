---
type: Explanation
language: en
title: Documentation conventions
description: How to write README and docs in SagaAI - structure, separation by type, what should live where.
tags: [documentation, conventions, explanation]
---

# Documentation conventions

[Русский](../../ru/development/readme-guidelines.md) · [English](readme-guidelines.md) · [中文](../../cn/development/readme-guidelines.md)

This document describes how the SagaAI documentation is organised and why it is
done that way. It is also the rule for future edits.

## Two parts

| Part | Task | Volume |
| --- | --- | --- |
| `README.md` | Show the project and bring the reader to a first launch | Up to ~200 lines |
| `docs/` | Answer any question on the merits | No limit |

The README does not try to be a complete manual: as soon as it starts explaining
subsystems, it stops being an entry point.

## Page types

Every `docs/` page belongs to one type, and that type is stated in its front
matter:

| Type | Which question it answers | Example |
| --- | --- | --- |
| `Tutorial` | "Teach me, I am new" | [First run](../getting-started/first-run.md) |
| `How-to` | "How do I do X" | [Installation](../getting-started/installation.md) |
| `Reference` | "What does this parameter mean" | [HTTP API](../api/http-api.md) |
| `Explanation` | "Why is it built this way" | [Security](../operations/security.md) |

**One page - one type.** If a text wants to be both a lesson and a reference,
that is two pages and a cross-link.

## File format

Files follow the **Open Knowledge Format**: YAML front matter, then ordinary
markdown.

```markdown
---
type: Reference
title: Название страницы
description: Одно предложение о содержании.
tags: [тема, подтема]
---

# Название страницы

Содержание.
```

Only `type` is mandatory. The other fields are recommended: without them a page
is harder to find and harder to connect with its neighbours.

## Navigation

- **Every directory starts with `index.md`** - it lists the pages with
  one-line descriptions.
- **The root `docs/index.md`** contains the map of sections and a "where to
  start" table.
- **Links** between pages are ordinary relative markdown links. They are what
  makes the documentation a connected graph rather than a set of files.

## Content rules

### Write for the reader, not for the author

Start with what the reader is looking for. Bad: "The module `core.x`
implements…". Good: "To connect an SSH server, open…".

### Do not explain the obvious

"Click the button to click the button" is redundant text. Every paragraph should
convey something the reader does not know.

### State the limitations explicitly

A "What does not work" section is more useful than a "Capabilities" section. The
reader came with a problem, not for advertising.

### Do not cite the sources of requirements

Requirements and constraints are stated directly. Phrases like "according to the
audit report" or "as a comparison with other products showed" are out of place
in documentation: they describe the history of decisions, not the system.

References to specifications, API documentation and licences that the code
implements or depends on are legitimate and necessary.

### Tables instead of paragraphs for enumerations

A list of five items of the same kind reads twice as fast in a table.

### Examples must work

Every command in the documentation has been checked. If an example does not run,
it is a documentation defect, not a trifle.

## Managed documents

Besides `docs/`, the root contains documents that the project itself maintains:

| File | Purpose | How it is updated |
| --- | --- | --- |
| `PROJECT_MAP.md` | Every file and its purpose | **Generated** |
| `AGENT.md` | Conventions and constraints for agents | Manually |
| `ARCHITECTURE.md` | A full description of the architecture | Manually |
| `CHANGELOG.md` | The history of changes | Manually |
| `SECURITY.md` | The security policy | Manually |
| `README.md` | The showcase of the project | Manually |

`PROJECT_MAP.md` is **not edited by hand**: it is rebuilt by the generator from
the descriptions, and a manual edit is lost at the next regeneration.

## Currency

The documentation is updated **in the same task** as the code it describes. A
separate request "update the documentation" is not required, and putting it off
"for later" means outdated documentation.

A check: if a change alters behaviour visible to the user, it requires an edit of
the affected document - otherwise the task is not finished.

## Language

- User documentation - in the user's language.
- Code comments - in English.
- UI strings - only through localizations.

## Related sections

- [README.md](../../../README.md) - the showcase
- [AGENT.md](../../../AGENT.md) - conventions for agents
- [Code structure](code-layout.md)
