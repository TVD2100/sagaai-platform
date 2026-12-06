---
type: How-to
language: en
title: Troubleshooting
description: SagaAI diagnostics - symptom, cause, action; where to look at the logs and how to check the installation.
tags: [troubleshooting, diagnostics, how-to]
---

# Troubleshooting

[Русский](../../ru/operations/troubleshooting.md) · [English](troubleshooting.md) · [中文](../../cn/operations/troubleshooting.md)

## The first step is always the same

```bash
sagaai doctor --verbose
```

The command changes nothing and checks: the interpreter, the data directories,
the dependencies, both databases and the schema revision, write permissions, the
encryption key, the API tokens, the scheduler.

## Launch and installation

| Symptom | Cause | Action |
| --- | --- | --- |
| `streamlit: command not found` | The package is not in PATH | `python3 -m streamlit run app.py` |
| `ModuleNotFoundError: core` | Launched not from the root of the copy | Change to the root and repeat |
| No built-in employees | The installation is not in `-e` mode | `pip install -e .` |
| `Could not find a version that satisfies…` | A corrupted pip cache | `pip install --no-cache-dir -r requirements.lock` |
| Port 8501 is taken | Another process | `streamlit run app.py --server.port 8600` |
| A slow first launch | Creating directories and migrations | This is normal, it happens once |

## Providers and models

| Symptom | Cause | Action |
| --- | --- | --- |
| An empty model list | The provider key is not set | [Providers](../getting-started/providers.md) |
| `api_key_missing` | The key was not saved | Check the "Providers" page |
| `provider_http_error` 401/403 | The key is wrong or expired | Reissue the key |
| `provider_http_error` 429 | The provider's limit | Wait or change the model |
| `network_error` | DNS, connection refused, the gateway | Check the network and the proxy |
| `provider_truncated` | The budget went to reasoning | Lower `reasoning_effort` |
| A model disappeared from the list | It is not among "available to orchestrators" | Check the list on the "Providers" page |
| The employee does not finish the task | The model handles tools poorly | Choose a model from the verified list |

## Employees and tasks

| Symptom | Cause | Action |
| --- | --- | --- |
| "No folder selected" | A new dialog starts without a folder | Select a folder with the "Folder selection" block |
| The task is cut short by time | The time budget | Raise `deadline_seconds` or simplify the task |
| Out of steps | The step limit | Raise `max_steps` or split the task |
| The subagent does not answer | There is no result until it finishes | Wait or check the status |
| "Awaiting answer: N" | The subagent asked a question | Answer through the parent |
| The task does not start | Another run is under way in the dialog | Wait or cancel it |

## Knowledge bases

| Symptom | Cause | Action |
| --- | --- | --- |
| Search finds nothing | The base is not indexed | Run the indexing |
| Vector search is empty | No embeddings or no key | Enable `bm25` or configure YandexAI |
| A Cyrillic slug is refused | Latin letters or digits are required | Set the slug manually |
| The index is being rebuilt | The schema version changed | This happens once |

## Schedules

| Symptom | Cause | Action |
| --- | --- | --- |
| A schedule does not fire | The platform is closed | The scheduler lives inside the process |
| A stale heartbeat | The process is not ticking | Check whether the interface is open |
| A rule is paused | Three failures in a row | Look at the cause and resume |
| Gaps in the history | The platform was closed | This is `missed`, not a failure |

## HTTP API

| Symptom | Cause | Action |
| --- | --- | --- |
| 503 `api_disabled` | The API is off | Enable it on the "Access" page |
| 503 `api_not_configured` | No valid token | Create a token |
| 401 `invalid_token` | The token is revoked or wrong | Create a new one |
| 409 `run_in_progress` | A run is already under way in the dialog | Wait for it to finish |
| 429 `too_many_runs` | More than 2 root runs | Wait |
| 503 `db_not_ready` | The schema is not migrated | Start the platform once |
| The server does not start, code 3 | Another process holds the lock | Stop the second instance |
| 400 `host_not_allowed` | The `Host` header is outside the list | Use the correct address |

Details: [API errors](../api/errors.md).

## Security and the sandbox

| Symptom | Cause | Action |
| --- | --- | --- |
| `blocked_operation` | The deny floor | The command is forbidden in any configuration |
| `confirmation_required` for a subagent | The gate is on and there is no human | Rewrite the action without confirmation |
| `denied_by_user` | You pressed Deny | Repeat with a different approach |
| The isolation profile is unavailable | No provider of the required level | Install `bubblewrap`/Docker or change the profile |
| A secret got into the journal | The journal is not redacted | Clear `sandbox_runs` manually |

Details: [Sandbox](sandbox.md).

## Updates

| Symptom | Cause | Action |
| --- | --- | --- |
| "No updates" | The version matches | There really is no update |
| A signature error | The key or the signature did not match | Check `keys/` and the channel |
| `apply` refuses | The platform is running | Stop it |
| The update was applied partially | A failure in the middle of the replacement | The rollback is performed automatically |

## Where to look at the logs

| What | Where |
| --- | --- |
| HTTP API logs | The process's stderr; under systemd - journald |
| Sandbox logs | `<DATA_DIR>/logs/sandbox/*.log` |
| The sandbox run journal | The `sandbox_runs` table |
| Dialog transcripts | `<DATA_DIR>/history/<thread_id>/transcript.jsonl` |
| Task journals | `<DATA_DIR>/history/<thread_id>/task_states/` |
| The update history | `.dev_agent/updates/state.json` |

## When to go into the database

A direct query to the database is a diagnostic tool, not a way of working:

```bash
sqlite3 "$SAGAAI_DATA_DIR/sagaai.db" "SELECT name FROM sqlite_master WHERE type='table';"
```

Before querying an unfamiliar table, look at the schema:

```bash
sqlite3 "$SAGAAI_DATA_DIR/sagaai.db" "PRAGMA table_info(schedules);"
```

## Related sections

- [Configuration](configuration.md)
- [Data layout](data-layout.md)
- [Backup and restore](backup-restore.md)
- [API errors](../api/errors.md)
