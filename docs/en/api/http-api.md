---
type: Reference
language: en
title: HTTP API v1
description: The SagaAI HTTP API reference - starting the server, 17 routes, request and response schemas, behaviour.
tags: [api, http, rest, reference]
---

# HTTP API v1

[Русский](../../ru/api/http-api.md) · [English](http-api.md) · [中文](../../cn/api/http-api.md)

The HTTP API mirrors the capabilities of the chat page: the list of employees
and assistants, launching a dialog, polling a run with a long wait,
cancellation, reading messages.

## Starting

```bash
# через консоль (холодный старт + запуск)
sagaai serve
sagaai serve --host 0.0.0.0 --port 8765 --allow-remote

# напрямую
python3 -m core.gateway_launcher
```

| Parameter | Default value |
| --- | --- |
| Host | `127.0.0.1` |
| Port | `8765` |
| Workers | **1** (hard-coded) |
| Interactive documentation | disabled; `/openapi.json` is available |

### Startup requirements

| Check | Behaviour on failure |
| --- | --- |
| The API is enabled | Refusal, code 2 |
| A valid token exists | Refusal, code 2 |
| A non-loopback bind is confirmed | Refusal, code 2 |
| `uvicorn` is installed | Refusal, code 2 |
| The instance lock is free | Refusal, code 3 |

**One process is not a whim.** The run registry, the admission pool, the
notification mailbox and the cancellation flags live in the process memory. A
second process would give cancellation that never reaches the run, doubled
limits and a status that never becomes terminal - and all of that without a
single error.

## Prefixes

- `/v1` - the data routes.
- `/health`, `/ready`, `/version` - without a prefix.

## Routes

### Service

| Method | Path | Purpose |
| --- | --- | --- |
| GET | `/health` | Liveness from memory; does not open the DB |
| GET | `/ready` | Readiness; 503 when the schema is not applied |
| GET | `/version` | The platform version and the API contract version |

On failure `/ready` answers **503** with a `Retry-After: 5` header, and the body
contains `missing` (what is lacking) and `hint` (what to do).

### Employees and assistants

| Method | Path | Purpose |
| --- | --- | --- |
| GET | `/v1/agents` | The employees available to the token |
| GET | `/v1/agents/{slug}` | One employee; the prompt with `?with_prompt=true` |
| GET | `/v1/assistants` | All assistants |
| GET | `/v1/assistants/{assistant_id}` | One assistant |

### Dialogs

| Method | Path | Response | Purpose |
| --- | --- | --- | --- |
| POST | `/v1/dialogs` | **202** | Launching a dialog |
| POST | `/v1/dialogs/{run_id}/messages` | **202** | Adding a message and executing a step |

### Runs

| Method | Path | Response | Purpose |
| --- | --- | --- | --- |
| GET | `/v1/runs/{run_id}` | 200 | The state; `?wait=` for long polling |
| GET | `/v1/runs` | 200 | Recent runs |
| POST | `/v1/runs/{run_id}/cancel` | **202** | A cancellation request |
| POST | `/v1/runs/{run_id}/confirm` | **202** | Allowing or denying an operation |
| POST | `/v1/runs/{run_id}/answer` | **202** | Answering the agent's question |

### Threads

| Method | Path | Purpose |
| --- | --- | --- |
| GET | `/v1/threads` | A page of dialogs |
| GET | `/v1/threads/{thread_id}` | A window of dialog messages |
| GET | `/v1/search` | Search across messages |

**There are no streaming routes.** All responses are fully serialized JSON;
asynchronous work is modelled by the 202 + polling scheme.

## POST `/v1/dialogs`

### Request body

| Field | Type | Required | Default | Meaning |
| --- | --- | --- | --- | --- |
| `agent_slug` | string | **yes** | - | The employee |
| `message` | string | **yes** | - | The text of the first task |
| `workspace` | string | no | `""` | The absolute path of the project |
| `target_file` | string | no | `""` | A file for single-file mode |
| `thread_id` | string | no | `""` | Continue an existing dialog |
| `title` | string | no | `""` | The title of a new dialog |
| `mode` | string | no | `auto` | `auto` or `step` |
| `web_search` | bool | no | `false` | Enable web search |
| `safety` | bool | no | `true` | Prompt-injection protection |
| `auto_apply` | bool \| null | no | `null` | `null` = take it from the employee card |
| `max_steps` | int | no | `0` | `0` = the employee's limit |
| `deadline_seconds` | int | no | `0` | `0` → 3600 |
| `budget_tokens` | int | no | `0` | `0` → 2,000,000 |
| `file_context` | string | no | `""` | The file contents inline |
| `file_name` | string | no | `""` | The name of that file |

Unknown fields are **silently dropped**: a new client must not fail on an old
server.

`workspace` must start with `/`. Violations yield **400** `invalid_request`.

### The 202 response

| Field | Value |
| --- | --- |
| `run_id` | The run identifier to poll |
| `thread_id` | The dialog identifier |
| `status` | The initial status (`running`) |
| `agent_slug`, `workspace`, `mode` | An echo of the request |
| `created_at` | ISO-8601 UTC |
| `poll_after_ms` | The recommended pause before the first poll (2000) |
| `links` | `self`, `cancel`; `events` is always `null` |

The `Location` header points to the run route.

## GET `/v1/runs/{run_id}`

`?wait=` sets long polling; the value is **truncated to 25 seconds**.

### Response fields

| Field | Value |
| --- | --- |
| `run_id`, `root_run_id`, `parent_run_id`, `thread_id` | Identifiers |
| `agent_slug` | The employee |
| `status` | `running`, `done`, `failed`, `cancelled` or a waiting phase |
| `stop_reason`, `error_code`, `summary` | The outcome |
| `steps_used` | The number of steps |
| `tokens_used` | `{"in", "out", "cache"}` |
| `artifacts` | The files produced |
| `depth`, `background` | The place in the tree |
| `live` | `false` = the record was restored from the store and does not live in this process |
| `heartbeat_age_s`, `stale_reason` | The freshness of a non-live run |
| `pending_input` | What is needed from the caller |
| `created_at`, `terminal`, `waited_ms` | Service fields |

### Statuses

| Status | Meaning |
| --- | --- |
| `running` | Executing |
| `done` | Finished successfully |
| `failed` | An error |
| `cancelled` | Cancelled |
| `awaiting_input` | Waiting for an answer to a question |
| `awaiting_user` | Waiting for the user |
| `awaiting_approval` | Waiting for approval of a plan or an operation |

### `pending_input`

| Field | Value |
| --- | --- |
| `kind` | `plan_approval`, `confirmation`, `sanitized`, `question`, `unfinished` |
| `tool`, `args`, `reasons`, `code` | The parameters of the suspended operation |
| `question` | The agent's question |
| `plan` | The plan text |

## POST `/v1/runs/{run_id}/confirm`

| Field | Type | Meaning |
| --- | --- | --- |
| `decision` | string | **yes**, exactly `allow` or `deny` |
| `ttl_seconds` | int | 0…3600, default 0 |

The decision is taken from the **server-side** `pending_input`, not from the
request body: the client cannot confirm an operation the server never suspended.

If the run is not waiting for a confirmation - **409** `nothing_to_confirm`.

## POST `/v1/runs/{run_id}/cancel`

The body is optional. `cascade` defaults to **`true`** - child runs are cancelled
too.

## POST `/v1/runs/{run_id}/answer`

| Field | Type | Meaning |
| --- | --- | --- |
| `answer` | string | **yes**, non-empty |

The answer returns a `RunOut`. The answer continues **the same** task from the
stopping point.

## GET `/v1/threads`

| Parameter | Default |
| --- | --- |
| `slugs` | `""` (all) |
| `date_from`, `date_to` | `""` |
| `date_field` | `updated` |
| `limit` | 50 (1…200) |
| `offset` | 0 |
| `order` | `desc` |

## GET `/v1/threads/{thread_id}`

| Parameter | Default |
| --- | --- |
| `offset` | 0 |
| `limit` | 50 (1…200) |
| `include_tool_results` | `false` |

`index` in a message is the **absolute** position in the dialog, not the page
offset.

## GET `/v1/search`

| Parameter | Default |
| --- | --- |
| `query` | required, at least 1 character |
| `slugs` | `""` |
| `regex` | `false` |
| `include_tool_results` | `false` |
| `max_results` | 20 (1…100) |

## Contract behaviour facts

| Fact | Details |
| --- | --- |
| Concurrent root runs | **2**; a third gets 429 `too_many_runs` |
| One live run per dialog | A second one gets 409 `run_in_progress` |
| Long polling | No more than 25 s |
| `run_id` format | `r_` + 28 hex; otherwise 400 |
| Someone else's dialog | **404**, not 403 - protection against enumeration |
| `POST /v1/dialogs/{run_id}/messages` | Accepts a `run_id`, works only for a live run |
| Run records | Kept for 14 days, cleanup once an hour |
| Server shutdown | 30 s of waiting, then live runs are marked `interrupted` |

## Example

```bash
# запуск
curl -sS -X POST http://127.0.0.1:8765/v1/dialogs \
  -H "Authorization: Bearer saga_…" \
  -H "Content-Type: application/json" \
  -d '{"agent_slug": "dev_agent", "message": "Проверь README"}'

# опрос с ожиданием
curl -sS "http://127.0.0.1:8765/v1/runs/r_abc…?wait=20" \
  -H "Authorization: Bearer saga_…"
```

## Related sections

- [Authentication](authentication.md)
- [Errors](errors.md)
- [Console](cli.md)
