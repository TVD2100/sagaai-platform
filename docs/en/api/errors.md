---
type: Reference
language: en
title: API errors
description: The SagaAI API error envelope - body format, codes, HTTP statuses and retry rules.
tags: [api, errors, reference]
---

# API errors

[Русский](../../ru/api/errors.md) · [English](errors.md) · [中文](../../cn/api/errors.md)

## The main rule

**The HTTP status describes the operation. `error_code` describes what exactly
happened.**

That is why a provider failure inside a run answers **200** with
`error_code=provider_error`: the call succeeded, the work did not.

## Body format

```json
{
  "ok": false,
  "error": "Thread not found",
  "error_code": "thread_not_found",
  "request_id": "req_9f21ab3c7d10",
  "thread_id": "20261206_...",
  "retryable": true
}
```

| Field | Value |
| --- | --- |
| `ok` | Always `false` |
| `error` | A human-readable message |
| `error_code` | The machine code |
| `request_id` | Correlates with the server log |
| `retryable` | Present only for codes that make sense to retry |
| additional fields | Details are **hoisted to the top level** rather than nested in `details` |

## Headers

| Code | Header |
| --- | --- |
| Codes with a delay | `Retry-After: <seconds>` |
| `unauthorized`, `invalid_token`, `token_expired` | `WWW-Authenticate: Bearer realm="sagaai"` |

## Main codes

### Authentication

| Code | HTTP | Meaning |
| --- | --- | --- |
| `unauthorized` | 401 | The header is missing or malformed |
| `invalid_token` | 401 | The token matched no record |
| `token_expired` | 401 | The expiry has passed |
| `api_disabled` | 503 | The API is disabled in the settings |
| `api_not_configured` | 503 | The API is enabled but no valid token exists |
| `too_many_attempts` | 429 | More than 10 failures per minute from one IP |

### Request

| Code | HTTP | Meaning |
| --- | --- | --- |
| `invalid_request` | 400 | The body or the path failed validation |
| `payload_too_large` | 413 | The body exceeded the transport limit |
| `context_too_large` | 413 | The context exceeded the budget |
| `agent_not_allowed` | 403 | The slug is outside the token scope |
| `unknown_agent` | 404 | No such employee |
| `unknown_assistant` | 404 | No such assistant |
| `not_implemented` | 501 | The feature is not enabled |

### Runs and dialogs

| Code | HTTP | Meaning |
| --- | --- | --- |
| `thread_not_found` | 404 | No dialog **or** it is outside the scope |
| `run_not_found` | 404 | No run, or it does not live in this process |
| `not_your_run` | 404 | A run of another tree |
| `run_in_progress` | 409 | A live run is already under way in the dialog |
| `too_many_runs` | 429 | The admission pool is full (limit 2) |
| `nothing_to_confirm` | 409 | The run is not waiting for a confirmation |
| `nothing_to_answer` | 409 | The run is not waiting for an answer |
| `run_already_finished` | 409 | The run has already finished |
| `resume_unavailable` | 409 | Continuation is not possible |
| `resume_chain_limit` | 409 | The chain of continuations is exhausted |
| `question_limit` | 409 | The question rounds are exhausted |
| `too_many_parked` | 429 | Too many parked runs |
| `limit_exceeded` | 429 | The delegation limit has been reached |

### Infrastructure

| Code | HTTP | Meaning |
| --- | --- | --- |
| `db_not_ready` | 503 | The schema has not been migrated |
| `store_unavailable` | 500 | The run store is unavailable |
| `binding_busy` | 503 | The working-folder lock was not acquired |
| `internal_error` | 500 | An internal server error |
| `host_not_allowed` | 400 | The `Host` header is outside the allowed list |

## Handlers and the differences from FastAPI

| Case | Behaviour |
| --- | --- |
| A validation error | **400**, not 422; the `input` field is **removed** from the response |
| An unknown path/method | 404/405 in the common envelope |
| An unhandled exception | 500 `internal_error` **without traceback text** |

422 is deliberately not used: many clients read it as "the server broke". The
`input` field is removed so that a token accidentally sent in the body does not
come back in the response.

A traceback is not returned because it contains paths, SQL and configuration
fragments. The full exception is written to the log together with `request_id`.

## Model provider errors

These codes do not arrive as an HTTP response but inside a run - in `error_code`
and `summary`:

| Code | Meaning |
| --- | --- |
| `api_key_missing` | The provider key is not set |
| `provider_http_error` | A non-200 from the provider |
| `provider_response_error` | 200, but `status=failed` |
| `provider_truncated` | The budget was spent on reasoning, no visible answer |
| `request_timeout` | The request timed out |
| `network_error` | DNS, connection refused, gateway 502/503/504 |
| `context_window_exceeded` | The payload did not fit even after dropping history |

## Retry policy

| Class | Retry |
| --- | --- |
| `request_timeout`, `network_error` | Yes, up to 3 attempts with a 30 s pause |
| `provider_http_error` with 4xx | No |
| `provider_http_error` with 500 | No |
| `provider_http_error` with 502/503/504 | Yes - the request never reached the model |
| `retryable: true` in the body | Yes |

## Related sections

- [HTTP API](http-api.md)
- [Authentication](authentication.md)
- [Troubleshooting](../operations/troubleshooting.md)
