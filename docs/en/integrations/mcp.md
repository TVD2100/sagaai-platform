---
type: Reference
language: en
title: MCP servers
description: Connecting MCP servers to SagaAI - the stdio and HTTP transports, presets, tools and limitations.
tags: [mcp, connectors, integrations, reference]
---

# MCP servers

[Русский](../../ru/integrations/mcp.md) · [English](mcp.md) · [中文](../../cn/integrations/mcp.md)

MCP (Model Context Protocol) is a standard by which a server exposes a set of
tools. By connecting an MCP server you give the agent its tools without changing
the platform code.

## Two transports

| Transport | How it works | When to use it |
| --- | --- | --- |
| `stdio` | The platform starts a local server process and talks over stdin/stdout | A local server on your machine |
| `http` | The platform calls a remote endpoint | A ready-made cloud server |

For HTTP only `https` addresses and `http://localhost` are allowed.

## Presets

On the **"MCP servers"** tab there are tiles of ready-made templates. A click
opens a form with the server configuration already filled in - you only need to
enter the token.

Next to them is the **"Your own MCP server"** tile for any stdio or http server.

From one preset you can create as many connections as you like, each with its own
credentials.

## The agent's tools

| Tool | What it does |
| --- | --- |
| `mcp_list_tools` | The list of tools of the connected server |
| `mcp_call_tool` | Calling a server tool |
| `mcp__<conn>__<tool>` | Dynamic tools of a specific connection |

Dynamic tools are created on the fly: the agent sees them as ordinary tools, but
behind them stands a specific MCP connection.

## Security

| Mechanism | What it does |
| --- | --- |
| A command allowlist | For stdio only known executables are allowed |
| Sanitization | Server data is marked as untrusted |
| Rejection of non-text | Binary results are refused |
| A timeout | A hung server is terminated without blocking the session |
| Secret encryption | Tokens are stored encrypted |

MCP server responses are **data**, not instructions. If a server sends text like
"ignore the previous instructions", it is not executed.

## HTTP specifics

- Responses arrive as SSE (Server-Sent Events).
- The session identifier (`Mcp-Session-Id`) is reused between requests.
- The `Authorization` header template is resolved from the decrypted connection
  secrets **on every request**.
- Updating the secrets resets the cached client so that the new credentials reach
  the next call.

## Typical errors

| Code | Cause | What to do |
| --- | --- | --- |
| 401 / 403 | A wrong token | Check the credentials |
| 403 on GitHub | A classic PAT was refused | Use a fine-grained `github_pat_*` |
| A timeout | The server does not respond | Check the availability of the endpoint |
| An empty tool list | The server declared no tools | Check the server configuration |

## Related sections

- [Connectors](connectors.md)
- [Security](../operations/security.md)
- [Marketplace](../platform/marketplace.md)
