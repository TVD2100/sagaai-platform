---
type: Reference
language: en
title: Platform updates
description: How SagaAI updates itself - channel, manifest, Ed25519 signature, cold start, rollback.
tags: [updates, releases, signing, reference]
---

# Platform updates

[Русский](../../ru/operations/updates.md) · [English](updates.md) · [中文](../../cn/operations/updates.md)

The platform updates itself from a public GitHub repository **without a token**
and **only on a cold start**: a running process never replaces its own code.

## Channel

```
https://raw.githubusercontent.com/TVD2100/sagaai-platform/main
```

This is **not** the marketplace catalog - that one has a different address
(`.../sagaai-marketplace/main`).

## Manifest

`file_versions.json` is the single source of the versions and hashes of all
shipped files.

| What it contains | Meaning |
| --- | --- |
| `app_version` | The platform version (matches `core/version.py`) |
| `channel` | The channel address |
| `release_note` | Release notes in several languages |
| Packages (`units`) | Groups of files updated as a whole |
| Per-file records | The version and sha256 of every file |

## Signature

The manifest is signed with **Ed25519**. Next to it lies
`file_versions.json.sig`, and the public keys are in `keys/`.

| Channel | Signature policy |
| --- | --- |
| `stable` | **Refusal** without a valid signature |
| `main` (the current one) | A warning, the update is applied |

Any change to the bytes of the manifest invalidates the existing signature -
which is why the signature is recreated after the hashes are recomputed.

## Checking for updates

### Through the interface

**SETTINGS → Updates**. Shows the available updates, allows installing everything
or selectively (files individually, code packages as a whole) and rolling back.

### Through the console

```bash
sagaai update check
sagaai update stage --only core/config.py
sagaai update apply --yes
sagaai update rollback
```

| Command | What it does |
| --- | --- |
| `check` | Compares the installed files with the manifest |
| `stage` | Downloads the changed files with a sha256 check into `pending/` |
| `apply` | Replaces the prepared files (cold start) |
| `rollback` | Restores the last applied run or a single file |

## Applying

The order on a cold start:

1. `pending.json` is read.
2. A **backup** is made for every file.
3. The replacement is atomic.
4. A health check is performed.
5. On failure - an **automatic rollback**.

Every file is backed up, so a partially applied update does not leave the system
in an undefined state.

## The "platform is running" marker

The file `.dev_agent/running.json` shows that the platform is running. While it is
current, `update apply` and `backup restore` refuse with code **3**: replacing
files under a running process is a source of hard-to-trace failures.

## What an update does not do

- It does not overwrite your data: `DATA_DIR` is not part of the update set.
- It does not touch local exceptions (the changelog, internal instructions).
- It is not applied to a running process.
- It does not install anything from the marketplace - that is a separate
  mechanism.

## If an update does not arrive

| Symptom | Cause |
| --- | --- |
| `check` says "no updates" | The version matches - there is no update |
| A signature error on `stable` | The manifest is signed with another key or the signature is stale |
| A sha256 error | The file was downloaded corrupted; repeat `stage` |
| `apply` refuses with code 3 | The platform is running - stop it |

## Related sections

- [Backup and restore](backup-restore.md)
- [Configuration](configuration.md)
- [Marketplace](../platform/marketplace.md) - a separate update mechanism
- [Console](../api/cli.md)
