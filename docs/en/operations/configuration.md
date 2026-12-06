---
type: Reference
language: en
title: Configuration
description: All SagaAI environment variables and settings keys - purpose, default values, priorities.
tags: [configuration, environment, reference]
---

# Configuration

[Русский](../../ru/operations/configuration.md) · [English](configuration.md) · [中文](../../cn/operations/configuration.md)

The platform has two layers of configuration: **the settings table in the
database** and **environment variables**. The values from the form take
precedence: an environment variable is used only if the corresponding field in
the database is empty.

## Environment variables

### Paths and data

| Variable | Default | Meaning |
| --- | --- | --- |
| `SAGAAI_DATA_DIR` | the installation root | The root of all working data |
| `SAGAAI_INSTALL_ROOT` | the installation root | The installation root for console commands |

### Encryption

| Variable | Default | Meaning |
| --- | --- | --- |
| `SAGAAI_ENCRYPTION_KEY` | not set | The Fernet key as text; **the highest priority** |
| `SAGAAI_KEY_FILE` | `~/.sagaai/encryption_key` | The path to the key file (mode 0600) |

### Access

| Variable | Default | Meaning |
| --- | --- | --- |
| `SAGAAI_AUTH_PASSWORD` | not set | The interface password, if the form is empty |

### Network and TLS

| Variable | Default | Meaning |
| --- | --- | --- |
| `SAGAAI_VERIFY_TLS` | `true` | Certificate verification; `0/false/no/off` disables it |
| `SAGAAI_NETWORK_RETRY_DELAY` | `30` | The pause between network retries, seconds |
| `SAGAAI_NETWORK_RETRY_ATTEMPTS` | `3` | The number of attempts in a row |
| `REQUESTS_CA_BUNDLE` | not set | The path to a PEM with a root CA for all HTTPS requests |

### Providers

| Variable | Meaning |
| --- | --- |
| `SAGAAI_<SERVICE>_KEY` | The provider API key, if the field in the database is empty |
| `SAGAAI_<SERVICE>_KEY2` | A second parameter (for example, Folder ID) |

`<SERVICE>` is the service key in upper case, for example `SAGAAI_DEEPSEEK_KEY`.

### HTTP API

| Variable | Default | Meaning |
| --- | --- | --- |
| `SAGAAI_API_ENABLED` | not set | `1` starts the API even with the switch off |
| `SAGAAI_API_BIND` | not set | `host:port`, overrides the settings |
| `SAGAAI_API_ALLOW_REMOTE` | not set | `1` confirms a non-loopback bind |
| `SAGAAI_API_LOG_LEVEL` | `INFO` | The server logging level |

### Publication and signing

| Variable | Meaning |
| --- | --- |
| `SAGAII_SIGNING_KEY` | The Ed25519 private key for signing (note the double `I`) |
| `SAGAII_SIGNATURE_KEYRING` | The folder of trusted public keys (`keys/` by default) |

### Miscellaneous

| Variable | Meaning |
| --- | --- |
| `SAGAAI_DISABLE_FOLDER_DIALOG` | Disables the native folder selection dialog |
| `SAGAAI_SANDBOX_GRANTS` | A service marker of a nested sandbox |
| `XDG_CONFIG_HOME` | Adds `zsh/.zshrc` to the shell-profile scan |

## Import from the shell profile

The platform reads `export NAME=value` from `~/.zshrc`, `~/.zprofile`,
`~/.bashrc`, `~/.bash_profile`, `~/.profile` and `$XDG_CONFIG_HOME/zsh/.zshrc`,
adding only those names that are not already in the environment.

This means that a key exported in the shell profile is visible to the
application without any `.env`.

## Settings keys in the database

### Access

| Key | Default | Meaning |
| --- | --- | --- |
| `auth_enabled` | `false` | The master password switch |
| `auth_password` | `""` | The password (encrypted) |
| `auth_reask_hours` | `12.0` | The re-prompt interval |

### HTTP API

| Key | Default |
| --- | --- |
| `api_enabled` | `false` |
| `api_tokens` | `[]` |
| `api_bind_host` | `127.0.0.1` |
| `api_bind_port` | `8765` |
| `api_allow_remote` | `false` |

### Marketplace

| Key | Default |
| --- | --- |
| `marketplace.enabled` | `true` |
| `marketplace.base_url` | `""` |
| `marketplace.allow_code` | `true` |
| `marketplace.require_signature` | `false` |
| `marketplace.channel` | `main` |
| `marketplace.signature_keyring` | `""` |

### Employee settings that affect security

These keys live in the employee configuration, not in the global table:

| Key | Default | Meaning |
| --- | --- | --- |
| `env_isolation` | `true` | `false` = full access: the platform environment, without OS isolation |
| `chat_sandbox` | `true` | `false` forcibly enables the `off` profile |
| `sandbox_profile` | `""` | The profile name; empty = the policy default |
| `chat_safety_mode` | `false` | The confirmation gate for dangerous commands |
| `chat_injection_protection` | `true` | Prompt-injection protection |

## Settings priority

1. The value from the form (the database).
2. The environment variable, if the field is empty.
3. The default value.

For the encryption key the order is different: `SAGAAI_ENCRYPTION_KEY` takes
precedence over the key file.

## Verification

```bash
sagaai doctor --verbose
```

Shows the data directories, the dependencies, the state of the databases, write
permissions, and the presence of the encryption key and tokens.

## Related sections

- [Data layout](data-layout.md)
- [Model providers](../getting-started/providers.md)
- [Security](security.md)
