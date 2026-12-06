---
type: How-to
language: en
title: Backup and restore
description: SagaAI database snapshots, restore, schema migrations and what to save manually.
tags: [backup, restore, migration, how-to]
---

# Backup and restore

[Русский](../../ru/operations/backup-restore.md) · [English](backup-restore.md) · [中文](../../cn/operations/backup-restore.md)

## What needs to be preserved

| What | Where | Restored? |
| --- | --- | --- |
| `sagaai.db`, `devagent.db` | `<DATA_DIR>/` | Yes, from a snapshot |
| The encryption key | `~/.sagaai/encryption_key` | **No** - without it the secrets cannot be decrypted |
| `history/` | `<DATA_DIR>/` | Only if it was copied |
| `orchestrators/`, `assistants/` | `<DATA_DIR>/` | Only if it was copied |
| `rag_bases/`, `skills/` | `<DATA_DIR>/` | Only if it was copied |
| `personal/`, `agents_data/` | `<DATA_DIR>/` | Only if it was copied |
| `connectors/` | `<DATA_DIR>/` | Only together with the key |
| `apps/` | the installation root | Only if it was copied |

**The main rule:** a database snapshot without the encryption key is useless for
connections and API keys. Keep the key separately from the snapshots.

## Database snapshots

```bash
sagaai backup create --label "перед обновлением"
sagaai backup list
```

`create` makes a snapshot with the SQLite engine (rather than by copying the
file), so the snapshot is consistent even while writing is active. The snapshot
manifest stores the sha256 of every member.

## Restore

```bash
sagaai backup restore 20261206T0030
```

The order:

1. Check that the platform is not running.
2. A **safety snapshot** of the current state.
3. An integrity check of the snapshot being restored.
4. Replacing the files.

While the platform is running, restore refuses with code **3**.

## Migrations

```bash
sagaai migrate --yes
```

The order:

1. A snapshot before the migration (unless `--no-backup` is given).
2. Applying the schema migrations.
3. An integrity check afterwards.

If a migration step fails, an **automatic rollback** is performed.

Migrations are also applied on an ordinary cold start: the platform will not
open a database with a mismatched schema.

## A full snapshot of the installation

The console command covers the databases. A full snapshot is made by copying
`DATA_DIR` in full:

```bash
# при остановленной платформе
tar czf sagaai-full-$(date +%Y%m%d).tar.gz \
  -C "$SAGAAI_DATA_DIR" . \
  -C ~/.sagaai encryption_key
```

Stop the platform so that the snapshot is consistent: SQLite in WAL mode may
have unmerged data in `-wal`.

## Restoring a full snapshot

1. Stop the platform.
2. Unpack the archive back into `DATA_DIR`.
3. Return the key file to `~/.sagaai/`.
4. Start the platform - the migrations will be applied automatically.
5. Check: `sagaai doctor --verbose`.

## Frequency

| What changes | How often |
| --- | --- |
| Dialogs and settings | Daily or before every significant piece of work |
| Before a platform update | Mandatory |
| Before a database migration | Mandatory (the command does it itself) |
| Before a mass installation from the marketplace | Recommended |

## Rolling back a single file

For project files (not databases) the DevAgent backup history is used:

- `show_history(path)` - the versions of the file;
- `restore_backup(path, version)` - the restore.

A backup is created automatically on every file overwrite by the agent.

## Related sections

- [Data layout](data-layout.md)
- [Updates](updates.md)
- [Troubleshooting](troubleshooting.md)
