---
type: Reference
language: en
title: Marketplace
description: The catalogue of ready-made SagaAI entities - types, installation, updates, conflicts and signatures.
tags: [marketplace, catalog, install, reference]
---

# Marketplace

[Русский](../../ru/platform/marketplace.md) · [English](marketplace.md) · [中文](../../cn/platform/marketplace.md)

The marketplace is a showcase of ready-made entities: employees, assistants,
skills, knowledge bases and MCP server templates. Installation takes one click, with
signature verification, a backup and a rollback.

## The catalogue is a separate repository

The catalogue lives in a **separate public repository**, not in this one:

```
https://raw.githubusercontent.com/TVD2100/sagaai-marketplace/main
```

Do not confuse it with the platform update channel
(`.../sagaai-platform/main`).

The catalogue is read **only when the button is pressed** - application startup stays
offline.

## Five sub-sections

| Sub-section | What it contains |
| --- | --- |
| Employees | Orchestrator folders |
| Assistants | Assistant folders |
| Skills | Packages of instructions and scripts |
| Knowledge bases | Ready-made RAG bases with an index |
| Connectors | MCP server templates |

Employees and assistants share one type `agent`, but are shown as different lists:
they are installed into different places, and a shared list would mix two products.

## Four installation types

| Type | What is deployed |
| --- | --- |
| Skill | The skill folder + a record in `skills.json` |
| Agent | The employee folder (with a config merge) or the assistant folder |
| Knowledge base | A manifest + sources + an index with `index_sha256` verification |
| MCP server | A template from which connections are created |

## The entity card

The card shows the licence, the required tools and platform
compatibility. The **"Advanced"** block lists the recommended bundle: each
item is labelled with a human-readable type name and its state, the checkboxes
are set according to "selected by default", and unavailable items stay
inactive - the intent of the bundle is fully visible.

## Installation

1. Open the card.
2. Tick the bundle items if needed.
3. Press **"Install"**.

The button is one: it installs both the entity itself and the ticked bundle items in a single
press. For an already installed entity the same button delivers only
the ticked items.

### What happens under the hood

1. The run journal is written **before** the files are changed.
2. The sha256 of the package is verified.
3. The result is moved atomically.
4. An interrupted run is recovered on a cold start.

That is why an installation does not leave half of the files behind.

If a later member of the bundle fails to install, the ones already installed are rolled back.

## Signature

The catalogue publishes `index.json.sig` and `entity.json.sig`. The client verifies them against
the keys from the installation's own `keys/` folder **before downloading the package**.

- The `stable` channel refuses an unsigned entity.
- Development channels read it and mark it as unverified.

Editing the manifest after publication makes it invisible to the client.

## Local edits and conflicts

An edit of an installed entity is detected by **comparing with the recorded
manifest**, not by the file time. On a conflict three paths are offered:

| Option | What it does |
| --- | --- |
| Keep your version | The catalogue does not overwrite the file |
| Take the catalogue version | With a backup of the replaced files |
| Fork under a new name | Both versions coexist |

For an assistant, attachments added by the user are preserved on update, and
an edited prompt is not overwritten by the catalogue.

## Updates

The marketplace section on the "Updates" page checks versions across all four
types and installs with the same conflict policy. A refusal for an individual
entity does not cancel the others: an incompatible platform, a requirement for
executable code with `allow_code` closed, an unaccepted licence.

## Run journal and rollback

The **"Undo this run"** button restores the files, the registry row and
`skills.json` byte for byte.

The journal is limited: 20 entries for skills and 3 for knowledge bases.

## Deletion

Deletion sets a marker, so the built-in import does not resurrect a deleted item on
the next start.

## Settings

| Key | Default | What it does |
| --- | --- | --- |
| `marketplace.enabled` | `true` | Hides the section entirely |
| `marketplace.base_url` | empty (= the production repository) | A custom catalogue |
| `marketplace.allow_code` | `true` | Allows the installation of executable files |
| `marketplace.require_signature` | `false` | Requires signatures |
| `marketplace.channel` | `main` | The channel |
| `marketplace.signature_keyring` | empty | Custom public keys |

`allow_code` is on by default because the catalogue currently contains only
the owner's entities; the toggle lets you close the catalogue to third parties
without changing code.

## The built-in Rag Base Creator skill

Installed right away on the first run and remains available without the catalogue:
the built-in copy occupies the same folder as the catalogue one, so the showcase
shows it as installed instead of offering a second one.

## Related sections

- [Skills library](../knowledge/skills.md)
- [Knowledge bases](../knowledge/rag.md)
- [MCP servers](../integrations/mcp.md)
- [Platform updates](../operations/updates.md)
