---
type: Reference
language: en
title: Integrations
description: SagaAI external service connectors - MCP, SSH/SFTP, GitHub REST.
tags: [integrations, connectors, mcp, ssh, github]
---

# Integrations

[Русский](../../ru/integrations/index.md) · [English](index.md) · [中文](../../cn/integrations/index.md)

A connector is a saved connection to an external service. Secrets are encrypted
with the installation key and are never shown in the interface.

## Pages

- [Connectors](connectors.md) - the general model, three tabs, connection memory.
- [MCP servers](mcp.md) - local stdio and remote HTTP, presets.
- [SSH and SFTP](ssh.md) - commands and files on a remote server.
- [GitHub](github.md) - repositories, files, commits over REST.

## Supported services

| Service | Transport | What it provides |
| --- | --- | --- |
| MCP (stdio) | A local process | The tools of the MCP server |
| MCP (HTTP) | A remote endpoint | The tools of the MCP server |
| SSH/SFTP | An SSH connection | Commands and files on the server |
| GitHub REST | The HTTPS API | Repositories, files, commits, tags |

## How it is enabled

1. Create a connection and fill in the credentials.
2. Test the connection.
3. Allow it to the employees that need it.

An agent sees only the connections it is allowed to use.

## Security

- Tokens and keys are encrypted.
- Every connection has an agent memory file - notes about the server and the
  limits, **without secrets**.
- Write operations (changing files, commits) go through the confirmation gate for
  dangerous commands.

Details: [Security](../operations/security.md).
