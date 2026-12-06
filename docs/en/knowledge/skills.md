---
type: Reference
language: en
title: Skills library
description: What a skill is in SagaAI, how it differs from an assistant, how it is laid out on disk and how to plug it in.
tags: [skills, agents, reference]
---

# Skills library

[Русский](../../ru/knowledge/skills.md) · [English](skills.md) · [中文](../../cn/knowledge/skills.md)

A **skill** is a package of files with instructions (and sometimes scripts) that
extends an agent's capabilities. A skill is not a profile in the database: it is
a folder in the library, registered in the registry.

## A skill and an assistant are different things

This is the most common confusion, so let us make it explicit.

| | Skill (`skill`) | Assistant (`assistant`) |
| --- | --- | --- |
| What it is | A package of files with instructions | A profile in the database |
| Where it lives | `DATA_DIR/skills/<folder>/` | `DATA_DIR/assistants/<slug>/` |
| Who uses it | The agent that invoked the skill | The user through the chat |
| How it is plugged in | Enabled in the employee settings | Selected in the sidebar |
| Can it contain code | Yes, helper scripts | Context files only |
| Model | None of its own - the agent's model works | Its own model and temperature |

A skill is not invoked automatically: the agent **manually** loads its instructions
with tools.

## On-disk layout

```
<DATA_DIR>/skills/
├── skills.json              # реестр
└── <folder>/
    ├── SKILL.md             # или AGENT_SYSTEM_PROMPT.md
    └── <файлы навыка>
```

A record in `skills.json`:

```json
{"id": "...", "name": "...", "description": "...", "folder": "..."}
```

The subsystem allows editing **metadata only** (name, description, folder
name). It never changes the skill files themselves.

## How to plug in a skill

In the employee settings, on the "Skills" tab, tick the ones you need. Enabled
skills become available to the agent's tools.

## How an agent uses a skill

1. `list_skills_library()` - the list of installed skills with their identifiers.
2. `get_skill_folder(skill_id)` - the path and the file list.
3. `get_skill_prompt(skill_id)` - the skill instructions into the context.
4. `get_skill_file(skill_id, filename)` - individual files.

Skill folders live **outside** the project working folder, so ordinary file
reading does not reach them - only these tools do.

## Installation methods

| Method | What it accepts |
| --- | --- |
| ZIP archive | A single skill or a repository with a skill sub-folder |
| Local folder | A skill folder directly |
| GitHub URL | `github.com/owner/repo`, a link to a sub-folder or a branch archive |
| Marketplace | A ready-made skill from the catalogue |

### Installation safety

- ZIP extraction is protected against path traversal.
- Downloading from GitHub is limited to a single repository or sub-folder.
- Sizes are limited.

## Creating a skill from a description

DevAgent can create skills from a natural-language request and also
adapt skills from other AI agent ecosystems. The process is described in the
built-in Skill Developer instruction.

## The built-in Rag Base Creator skill

Installed on the first run and available without the catalogue. It assembles knowledge bases
from markdown documents: chunking with a context header, writing the manifest and
the index. It is the one that sets those defaults (1800 characters, overlap 0)
which differ from the core values.

## Where to look

**SETTINGS → Skills library** - the list, installation, editing
metadata, deletion.

## Related sections

- [Knowledge bases](rag.md)
- [Employees](../platform/orchestrators.md)
- [Marketplace](../platform/marketplace.md)
- [DevAgent tools](../agents/dev-agent-tools.md)
