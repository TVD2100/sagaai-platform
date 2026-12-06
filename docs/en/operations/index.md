---
type: Reference
language: en
title: Operations
description: Configuration, data layout, backups, updates, security, the sandbox and troubleshooting.
tags: [operations, admin, configuration]
---

# Operations

[Русский](../../ru/operations/index.md) · [English](index.md) · [中文](../../cn/operations/index.md)

This section is for whoever is responsible for a running installation: where the
data lives, how to preserve it, how to restrict access and what to do when
something breaks.

## Pages

- [Configuration](configuration.md) - all environment variables and settings keys.
- [Data layout](data-layout.md) - what lives where on disk.
- [Backup and restore](backup-restore.md) - snapshots, restore, migrations.
- [Updates](updates.md) - channel, signature, cold start, rollback.
- [Security](security.md) - the threat model, without embellishment.
- [Sandbox](sandbox.md) - isolation profiles, the confirmation gate, limitations.
- [Troubleshooting](troubleshooting.md) - symptom → cause → action.

## Production installation checklist

1. Move the data out of the copy: `SAGAAI_DATA_DIR=/var/lib/sagaai`.
2. Keep the encryption key separately from the databases.
3. Enable the interface password if the port is reachable from outside localhost.
4. Put a TLS proxy in front of the HTTP API if it faces outward.
5. Set up regular database snapshots (`sagaai backup create`).
6. Check the installation: `sagaai doctor --verbose`.

## Related sections

- [Installation](../getting-started/installation.md)
- [Model providers](../getting-started/providers.md)
