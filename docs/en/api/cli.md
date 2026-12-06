---
type: Reference
language: en
title: The sagaai console
description: Reference for the SagaAI console command - all commands, flags, exit codes and the JSON output shape.
tags: [cli, console, reference]
---

# The `sagaai` console

[Русский](../../ru/api/cli.md) · [English](cli.md) · [中文](../../cn/api/cli.md)

The console is the third equal entry point into the platform: for a server
without a browser, cron jobs, CI and initial setup.

## Ways to run it

| Form | When it works |
| --- | --- |
| `sagaai` | After `pip install -e .` |
| `python3 -m sagaai` | Always, from the root of the copy |
| `./bin/sagaai` | Always; the launcher adds the root to `sys.path` itself |

All three call the same function - the behaviour is identical.

**The console imports neither Streamlit nor the HTTP stack**: on a server without
them every command works except launching the interface itself.

## Global flags

| Flag | Action |
| --- | --- |
| `--json` | Exactly one JSON object on stdout |
| `--version`, `-V` | The platform version, exit with code 0 |
| `--help` | Help for the command |

`--version` is processed **before** the command tree is parsed, so a broken
command module cannot hide the version.

Running without a command prints the help and returns **2**.

## Commands

### `sagaai doctor`

Diagnoses the installation **without changing anything**.

```bash
sagaai doctor --verbose
```

Checks: the interpreter version, the data directories, the dependencies, both
databases and the schema revision, write permissions, the encryption key, the API
tokens, the scheduler.

Any ERROR-level check yields code **1**; warnings do not count as a failure.

### `sagaai run`

Gives a task to an employee and waits for the result.

```bash
sagaai run --agent dev_agent --task "Проверь README" --json
```

| Flag | Meaning |
| --- | --- |
| `--agent SLUG` | **Required** |
| `--task TEXT` | **Required** |
| `--workspace PATH` | The working folder |
| `--max-steps N` | The step limit |
| `--timeout SECONDS` | The wait, 3600 by default |

Exit code specifics:

| Situation | Code |
| --- | --- |
| The run finished successfully | 0 |
| The run failed or was cancelled | 1 |
| A **pause** (plan, question, confirmation) | **0** - this is a result, not an error |
| The wait expired | **3**, and the work is **not** cancelled |

### `sagaai serve`

Starts the HTTP API.

```bash
sagaai serve --host 0.0.0.0 --port 8765 --allow-remote
```

| Flag | Meaning |
| --- | --- |
| `--host` | The bind host |
| `--port` | The port |
| `--allow-remote` | Confirms a non-loopback bind |

The command does a cold start and hands control over to the single server
implementation.

### `sagaai ui`

Starts the web interface.

```bash
sagaai ui --port 8600 --headless
```

| Flag | Meaning |
| --- | --- |
| `--port` | The port, 8501 by default |
| `--headless` | Do not open a browser |
| after `--` | Arguments passed to Streamlit |

Streamlit is launched as a **child process** and is not imported.

### `sagaai token`

Bearer token management.

```bash
sagaai token create --scope dev_agent --note "n8n" --expires 2026-12-31
sagaai token list
sagaai token revoke 3f9a1c02
```

| Subcommand | Arguments |
| --- | --- |
| `create` | `--scope SLUG` (repeatable, `*` by default), `--note TEXT`, `--expires YYYY-MM-DD` |
| `list` | - |
| `revoke` | `ID` (the public 8-character id) |

The token is printed **once**: only SHA-256 is stored.

### `sagaai update`

The update pipeline.

```bash
sagaai update check
sagaai update stage --only core/x.py
sagaai update apply --yes
sagaai update rollback core/x.py
```

| Subcommand | Arguments |
| --- | --- |
| `check` | `--channel URL\|dir` |
| `stage` | `--channel`, `--only PATH…` |
| `apply` | `--yes`, `--force` |
| `rollback` | `PATH` (optional), `--yes`, `--force` |

While the platform is running, `apply` refuses with code **3**. Files are
replaced with a backup.

### `sagaai backup`

Database snapshots.

```bash
sagaai backup create --label "перед миграцией"
sagaai backup list
sagaai backup restore 20261206T0030
```

| Subcommand | Arguments |
| --- | --- |
| `create` | `--label TEXT` |
| `list` | - |
| `restore` | `ID`, `--yes`, `--force` |

The snapshot is made by the SQLite engine, with an integrity check. A restore
makes a safety snapshot before replacing.

### `sagaai migrate`

Database migrations.

```bash
sagaai migrate --yes
```

| Flag | Meaning |
| --- | --- |
| `--yes` | Confirmation |
| `--no-backup` | Do not make a snapshot before the migration |

Order: snapshot → schema migrations → integrity check. If a migration fails, an
automatic rollback is performed.

### `sagaai agents`

The list of employees and their slugs.

```bash
sagaai agents --all
```

| Flag | Meaning |
| --- | --- |
| `--all` | Adds the description, the tools, `auto_apply` |

## Exit codes

| Code | Name | Meaning |
| --- | --- | --- |
| **0** | OK | The operation was performed |
| **1** | FAILURE | An attempt was made and failed |
| **2** | CONFIG | The request or the installation is not configured for this |
| **3** | CONFLICT | The resource is taken by another process or a live run |

The same block of codes is appended to the end of every command's `--help`, so
that no command describes them differently.

### Mapping to HTTP statuses

| HTTP | Code |
| --- | --- |
| 400, 401, 403, 404, 409, 413, 422, 501 | 2 |
| 429, 503 | 3 |
| 500 | 1 |

## The `--json` format

Success:

```json
{"ok": true, "command": "agents", "exit_code": 0, "version": "3.6.1", "data": {...}}
```

Error:

```json
{"ok": false, "command": "run", "exit_code": 1, "version": "3.6.1",
 "error": {"code": "run_failed", "message": "...", "hint": "..."}}
```

Progress goes to **stderr**, so the result is convenient to parse with a script.

## Confirmations

Destructive commands (`update apply`, `update rollback`, `migrate`,
`backup restore`) require confirmation:

| Situation | Behaviour |
| --- | --- |
| A terminal | A `[y/N]` prompt on stderr |
| A script without a TTY | Refusal, code **2**, with the hint `re-run with --yes` |
| An answer of "no" | Code **2**, `cancelled_by_user` |
| `Ctrl-C` / EOF | Code **2**, cancelled |

`y`, `yes`, `д`, `да` are accepted case-insensitively.

## Specifics

- The command never calls `sys.exit` and never prints a traceback.
- `SAGAAI_INSTALL_ROOT` overrides the installation root (needed by `update`,
  `backup restore`, `migrate`, `serve`, `ui`).
- The status markers are ASCII: `[ ok ] [warn] [fail] [ -- ]`.

## Related sections

- [HTTP API](http-api.md)
- [Authentication](authentication.md)
- [Updates](../operations/updates.md)
- [Backup and restore](../operations/backup-restore.md)
