---
type: Reference
language: en
title: SSH and SFTP
description: Connecting to a remote server from SagaAI - running commands, reading and writing files.
tags: [ssh, sftp, integrations, reference]
---

# SSH and SFTP

[Русский](../../ru/integrations/ssh.md) · [English](ssh.md) · [中文](../../cn/integrations/ssh.md)

An SSH connection gives the agent access to a remote server: running commands and
working with files.

## Requirements

The `ssh` dependency group (`paramiko`). It is imported lazily: without it the
rest of the platform's features work.

## Creating a connection

**SETTINGS → Connectors → General services → SSH**. Fill in:

| Field | What it sets |
| --- | --- |
| Name | The name of the connection |
| Host | The server address |
| Port | The SSH port (usually 22) |
| User | The account |
| Password or key | The authentication method |

After saving, press the connection test.

## Tools

| Tool | Arguments | What it does |
| --- | --- | --- |
| `ssh_exec` | `connector_id`, `command`, [`timeout`] | Runs one command, returns the exit code, stdout, stderr |
| `ssh_list_dir` | `connector_id`, [`path`] | A directory listing: name, path, type, size, time |
| `ssh_read_file` | `connector_id`, `path` | Reads a text file (UTF-8, up to 256 KB) |
| `ssh_write_file` | `connector_id`, `path`, `content`, [`create_dirs`] | Overwrites a file (up to 1 MB) |
| `ssh_upload_file` | `connector_id`, `local_path`, `remote_path` | Transfers a local file (up to 50 MB) |
| `ssh_test_connection` | `connector_id` | Tests the connection |

## Limitations

| Parameter | Value |
| --- | --- |
| Command timeout | up to 300 s |
| The size of stdout/stderr | up to 100 KB each |
| Reading a file | up to 256 KB |
| Writing a file | up to 1 MB |
| Transferring a file | up to 50 MB |

`ssh_exec` runs **one** command and returns the status, stdout and stderr.

## Security

- The credentials are encrypted with the installation key.
- The command goes through the confirmation gate for dangerous commands:
  destructive and network operations require permission.
- The connection memory holds notes about the server and the limits, but **not
  secrets**.

## Practice

- Read the file before overwriting: `ssh_read_file` → edit → `ssh_write_file`.
- For large files use `ssh_upload_file`: it verifies the transfer by sha256.
- Specify a timeout for long commands so that the step does not hang.

## Related sections

- [Connectors](connectors.md)
- [Security](../operations/security.md)
- [Sandbox](../operations/sandbox.md)
