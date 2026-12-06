---
type: Reference
language: en
title: API authentication
description: SagaAI Bearer tokens - format, storage, creation, scopes and brute-force protection.
tags: [api, auth, security, reference]
---

# API authentication

[Русский](../../ru/api/authentication.md) · [English](authentication.md) · [中文](../../cn/api/authentication.md)

The HTTP API uses **Bearer tokens**. The interface password has nothing to do
with the API: these are two independent mechanisms.

## Token format

| Property | Value |
| --- | --- |
| Scheme | `Authorization: Bearer <token>` - the only one |
| Prefix | `saga_` - so a leak is visible to a scanner |
| Entropy | 32 bytes (`secrets.token_urlsafe(32)`) |
| Length | about 47 characters |
| Maximum tokens | 16 per installation |

Rejected: a bare token without the scheme, Basic authentication, a token in the
query string.

## Storage

The token is stored **only as SHA-256**. It cannot be decrypted - only replaced.

| Record field | Value |
| --- | --- |
| `id` | The first 8 hex of SHA-256 - the public identifier |
| `sha256` | The token hash |
| `slugs` | The scope; `["*"]` = all employees |
| `created_at`, `expires_at` | Dates |
| `note` | Your label |

Consequence: **the token is shown once**. If you lost it, revoke it and create a
new one.

Why a hash and not encryption: an encrypted token can be restored given the
database and the key. A hash cannot.

## Creating a token

### Through the console (recommended for scripts)

```bash
sagaai token create --scope dev_agent --note "n8n" --expires 2026-12-31
```

The command prints the identifier, the scope, the expiry and **the token itself**
with a ready-made `curl` line. Unknown slugs produce a warning but not a refusal.

### Through the interface

**SETTINGS → Access**. This is the only process that writes the token table: two
processes writing at the same time would lose each other's keys.

### Expiry

`--expires YYYY-MM-DD` expands to **midnight UTC of the following day**, so "valid
through this day inclusive" works even if the token was created on that same day.

## Scopes

| `slugs` value | What is allowed |
| --- | --- |
| `["*"]` | All employees |
| `["dev_agent", "analyst"]` | Only the listed ones |
| `[]` | Nothing |

An employee outside the scope yields **403** `agent_not_allowed` with the fields
`agent_slug` and `allowed`.

Someone else's **dialog** yields **404**, not 403 - so that it cannot be
enumerated to find out whether it exists.

## Checks on every request

Order:

1. **Throttling.** 10 failures in 60 seconds from one IP → **429**
   `too_many_attempts`.
2. A snapshot of the settings and records (cached for 5 seconds).
3. The API is disabled → **503** `api_disabled`. A refusal, not a permission.
4. No valid token exists → **503** `api_not_configured`. Also a refusal: an
   enabled API without a token is not "let everyone in".
5. No header → **401** `unauthorized`.
6. The token was not found → **401** `invalid_token`.
7. The expiry has passed → **401** `token_expired`.
8. Success → the identity `{token_id, slugs, note}`, and the failure counter for
   the IP is reset.

Token comparison is constant-time, **all** records are checked, with no early
exit.

401 responses carry `WWW-Authenticate: Bearer realm="sagaai"`: a bare 401 does
not tell the client how to authenticate.

## Revocation

```bash
sagaai token revoke 3f9a1c02
```

Revocation takes effect within the cache - up to 5 seconds.

## What this mechanism does not protect

- **The web interface** is protected by a password on the "Access" page, not by
  a token.
- **The API has no TLS.** On a non-loopback bind the platform requires the
  `api_allow_remote` confirmation and warns that the token and the dialogs
  travel in the clear. Put a TLS-terminating proxy in front.
- **The `Host` restriction.** DNS-rebinding protection is enabled; with a
  wildcard bind (`0.0.0.0`) the check is deliberately switched off.

## Related sections

- [HTTP API](http-api.md)
- [Errors](errors.md)
- [Security](../operations/security.md)
