---
type: How-to
language: en
title: Model providers
description: How to configure API keys, choose the main model, the image recognition and generation models, and web search.
tags: [providers, models, api-keys, configuration]
---

# Model providers

[Русский](../../ru/getting-started/providers.md) · [English](providers.md) · [中文](../../cn/getting-started/providers.md)

SagaAI does not contain models of its own: it calls external APIs. All you
need to work is an access key of at least one provider.

## Supported providers

| Provider | API type |
| --- | --- |
| Yandex AI Studio | OpenAI-compatible |
| DeepSeek | OpenAI-compatible + a separate Anthropic-compatible endpoint for web search |
| Cloud.ru Foundation Models | OpenAI-compatible (including GigaChat) |

Provider definitions live in `defaults/services/*.json`. The model list is
part of that data, not of the code, so it can be updated without releasing a new
platform version.

## Where to set the key

### Method 1. The "Providers" page (recommended)

**SETTINGS → Providers**. For each provider there are key fields and service
parameters (for example, the Folder ID for Yandex). The values are encrypted with the
installation key and stored in the database.

### Method 2. Environment variables

```bash
export SAGAAI_DEEPSEEK_KEY="sk-…"
export SAGAAI_YANDEXAI_KEY="…"
export SAGAAI_YANDEXAI_KEY2="…"   # second parameter, e.g. Folder ID
```

The name is built as `SAGAAI_<SERVICE>_KEY`. The variable is used only
if the corresponding field in the database is empty: a value from the form always wins.

The platform also reads `export NAME=value` from shell profiles (`~/.zshrc`,
`~/.bashrc`, `~/.profile` and the like) and adds the names missing there to the
process environment.

## Which models are chosen where

| Model | Where it is assigned | What it does |
| --- | --- | --- |
| Main | On the employee's "Models" tab | All steps of the agent loop |
| Image recognition | In the same place | The `analyze_image` tool |
| Image generation | In the same place | The `generate_image` tool |
| Page loading | In the same place | The `url_fetch` tool |
| Web search | In the employee settings | The `web_search` tool |

### The "Models available to orchestrators" list

The main model and web-search model selectors show **only** models from
this list. It contains models whose work with tools has been confirmed -
otherwise the agent loop may not terminate.

The list is edited with a multi-select for each provider on the
"Providers" page and is reset with the "Restore built-in list" button.

The image recognition and generation models and the page loading model are **not
filtered**: they perform a single request rather than a tool loop.

### What happens if a model disappears from the list

The saved model stays in the settings with a warning. It is not
silently substituted: you must know that you are working with a model outside the
confirmed list.

## Web search

Web search is enabled with a toggle in the employee's chat panel. It uses a
separate search model - its selection is also limited to the list of
orchestrator-ready models.

The search depth is set by the `search_context_size` parameter: `low`, `medium` or
`high`.

## Page loading

The `url_fetch` tool becomes available to the employee if a page loading model is assigned
or the "Use Selenium" checkbox is on.

- The **page loading model** works through the provider's Search/Fetch API.
- **Selenium** opens the page in a headless browser; its visible text
  is converted to Markdown by the main model. It needs the `selenium` package and a browser
  driver; without them the tool returns an installation hint.

While Selenium is on, the page loading model selectors are hidden - the conversion is done by
the main model.

The tool validates the URL: only `http`/`https` are allowed, with no login and
password in the address, and private and local addresses are forbidden. The content
is sanitised, marked as untrusted data and limited to 30,000
characters.

## Encryption key

All secrets (API keys, passwords, connector tokens) are encrypted with a Fernet key.

| What | Where |
| --- | --- |
| Default key | `~/.sagaai/encryption_key` (mode 0600) |
| Custom key file path | `SAGAAI_KEY_FILE` |
| Key directly in a variable | `SAGAAI_ENCRYPTION_KEY` (highest priority) |

> **Keep the key safe.** Without it the stored secrets cannot be decrypted. When
> moving an installation to another machine, move the key together with the databases.

## Verification

1. Set the key.
2. Open any employee, the "Models" tab, choose a model.
3. Send a short task.
4. If a provider error comes back, check the key and the limits on the
   provider side.

`SAGAAI_VERIFY_TLS=false` disables TLS certificate verification. It is not
recommended: without verification keys can be intercepted. For a corporate
proxy use `REQUESTS_CA_BUNDLE` with a PEM file of your CA.

## Related sections

- [Configuration](../operations/configuration.md) - all environment variables.
- [Employees](../platform/orchestrators.md) - where models are assigned.
- [Troubleshooting](../operations/troubleshooting.md) - provider errors.
