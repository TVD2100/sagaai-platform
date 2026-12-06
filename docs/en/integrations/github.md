---
type: Reference
language: en
title: GitHub
description: Working with GitHub from SagaAI over REST - repositories, files, commits, tags, batch publishing.
tags: [github, git, integrations, reference]
---

# GitHub

[Русский](../../ru/integrations/github.md) · [English](github.md) · [中文](../../cn/integrations/github.md)

The **GitHub** connection gives the agent access to repositories over the REST
API: reading and writing files, creating commits and tags, publishing sets of
files in one commit.

## Requirements

A regular **Personal Access Token** (classic or fine-grained) with rights to the
required repository.

> If the GitHub MCP server answers 403 to a classic token, use a fine-grained
> `github_pat_*`. This is a limitation of that particular server, not of the
> platform.

## Creating a connection

**SETTINGS → Connectors → General services → GitHub**. Specify the name and the
token, then test the connection.

## Tools

### Repositories

| Tool | What it does |
| --- | --- |
| `ghr_list_repos` | The list of repositories of the account |
| `ghr_create_repo` | Creating a repository |
| `ghr_get_repo_info` | Repository metadata |
| `ghr_test_connection` | Testing the connection |

### Files

| Tool | What it does |
| --- | --- |
| `ghr_read_file` | Reading a file |
| `ghr_read_file_meta` | File metadata (`sha`, size) without the content |
| `ghr_upload_file` | Creating a **new** file |
| `ghr_update_file` | Updating an existing file |
| `ghr_delete_file` | Deleting a file |
| `ghr_list_files` | A listing of the top level of a directory |
| `ghr_get_tree` | The repository tree (recursive or not) |

### Batch publishing

| Tool | When to use it |
| --- | --- |
| `ghr_batch_commit` | Many files with their content in one commit |
| `ghr_batch_commit_paths` | Many local files from disk in one commit |
| `ghr_batch_upsert` | Mass creation/update skipping unchanged files |

`ghr_batch_commit_paths` is preferable for large files: the content does not have
to be embedded in the call.

### Commits and refs

| Tool | What it does |
| --- | --- |
| `ghr_get_commit` | A commit object by SHA |
| `ghr_get_ref` | The head of a branch |
| `ghr_create_ref` | Creating a branch or a tag |
| `ghr_create_tag` | A tag: lightweight or annotated |

## The correct order for editing a file

1. `ghr_read_file` - get the content and the **current `sha`**.
2. Make the change.
3. `ghr_update_file` with that `sha`.

Without a current `sha` the update is refused: this is how GitHub protects
against overwriting someone else's changes.

## Publishing several files

A single batch commit is preferable. The order:

1. `ghr_batch_commit_paths` (or `ghr_batch_commit`) with the commit message.
2. A post-check: `ghr_get_tree` plus a comparison of the blob SHA of every file.
3. A mismatch means the file did not arrive or an old version did - it is
   published in a separate commit and the comparison is repeated.

## Security

The GitHub write tools (`ghr_upload_file`, `ghr_update_file`,
`ghr_delete_file`, `ghr_batch_commit`, `ghr_batch_commit_paths`,
`ghr_batch_upsert`, `ghr_create_repo`) are marked as dangerous but are **not
blocked** - they carry no destructive commands. With the confirmation gate
enabled, these calls require permission.

## Limitations

- Files under `.github/workflows/*` cannot be published over the API - GitHub
  forbids it.
- Individual files have a size limit; for large ones use batch publishing from
  disk.
- The token has rights only to the repositories it was granted.

## Related sections

- [Connectors](connectors.md)
- [Security](../operations/security.md)
- [Sandbox](../operations/sandbox.md)
