---
type: Reference
language: en
title: API and console
description: The HTTP API v1 and the sagaai console command - a reference for routes, authentication, errors and commands.
tags: [api, cli, reference]
---

# API and console

[Русский](../../ru/api/index.md) · [English](index.md) · [中文](../../cn/api/index.md)

The platform has three equal entry points: the web interface, the HTTP API and
the console command. The first two share a single dialog launch contract, so the
answer to the same request is identical regardless of the transport.

## Pages

- [HTTP API](http-api.md) - 17 routes, request and response schemas.
- [Authentication](authentication.md) - Bearer tokens, scopes, throttling.
- [Errors](errors.md) - the error envelope, codes, HTTP statuses.
- [The `sagaai` console](cli.md) - commands, flags, exit codes.

## When to use what

| Task | Transport |
| --- | --- |
| Working as a human | The web interface |
| Integration with another system | The HTTP API |
| A server without a browser, cron, CI | The console |
| Initial setup and diagnostics | The console (`sagaai doctor`) |

## The shared core

All transports go through one layer, `core.gateway`. It imports neither
Streamlit, nor FastAPI, nor pydantic - which is why a dialog launch behaves the
same everywhere, and the response shape is declared by models rather than
assembled from keys.

## Related sections

- [Employees](../platform/orchestrators.md)
- [Security](../operations/security.md)
- [Configuration](../operations/configuration.md)
