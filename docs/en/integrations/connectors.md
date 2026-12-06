---
type: Reference
language: en
title: Connectors
description: The SagaAI connection model - creation, testing, the page tabs, connection memory and secret storage.
tags: [connectors, integrations, reference]
---

# Connectors

[Русский](../../ru/integrations/connectors.md) · [English](connectors.md) · [中文](../../cn/integrations/connectors.md)

A connector is a saved connection to an external service. One connection = one
set of credentials.

## The "Connectors" page

Built as a **list ↔ form**:

- clicking a service tile opens the creation form;
- a connection appears in the list only after **"Create"** is pressed;
- **"Cancel"** and **"← Back"** return to the list without creating anything;
- editing opens the same form full-page.

### Three tabs

| Tab | Contents |
| --- | --- |
| General services | The GitHub and SSH tiles |
| MCP servers | Presets and "Your own MCP server" |
| Connections | The cards of all saved connections |

The selected tab is **not reset** on clicks and saves.

## The connection card

Shows the service icon, the state of the credentials, and the test, edit and
delete buttons.

## Creation through DevAgent

DevAgent can create a connection right in the chat: first a **draft without
secrets**, then you fill in the credentials on the "Connectors" page.

The draft exists so that the agent can prepare the configuration (address,
command, header template) without seeing your secrets.

## Connection memory

Every connection has an agent memory file: notes about discovered limits, paths
and service rules. Secrets are not stored there.

The memory is read with the `get_connection_memory` tool and updated with
`set_connection_memory`.

## Where they are stored

```
<DATA_DIR>/connectors/<id>/
├── manifest.json    # конфигурация; секреты зашифрованы
└── memory.md        # заметки агента
```

## Secret storage

Secrets are encrypted with the installation's Fernet key. They are not displayed
in the interface: after saving, only the state "filled in" is visible.

If the encryption key is lost, the saved secrets cannot be decrypted - they will
have to be entered again.

## Testing a connection

`test_connection` validates the connection against the service and refreshes the
account information. The test does not change the configuration.

## Scope restriction

An employee sees only the connections it is allowed to use. The list of allowed
connections is set in the employee's settings.

## Related sections

- [MCP servers](mcp.md)
- [SSH and SFTP](ssh.md)
- [GitHub](github.md)
- [Security](../operations/security.md)
