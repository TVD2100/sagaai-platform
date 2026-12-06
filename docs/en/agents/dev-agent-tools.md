---
type: Reference
language: en
title: DevAgent tools
description: Reference for the agent's tools - reading, editing, search, code execution, delegation, memory, documents.
tags: [devagent, tools, reference]
---

# DevAgent tools

[Русский](../../ru/agents/dev-agent-tools.md) · [English](dev-agent-tools.md) · [中文](../../cn/agents/dev-agent-tools.md)

A reference for the tools the agent sees in its system prompt. Calls are issued
as fenced JSON blocks:

```json
{"tool": "read_file", "args": {"path": "README.md"}}
```

Several independent calls can be combined into one batch.

## Files and code

| Tool | Arguments | What it does |
| --- | --- | --- |
| `read_file` | `path`, [`offset`], [`limit`] | Reads a file in full or a window of it |
| `list_files` | [`subdir`], [`max_depth`] | Directory listing |
| `propose_file` | `path`, `content` | Full file write |
| `apply_patch` | `path`, `edits` | Targeted replacements by anchors |
| `verify_file` | `path`, [`expected_substrings`] | Reads the file back and checks its contents |
| `search_in_files` | `query`, [`regex`], [`subdir`], [`extensions`] | Text search across the project |
| `scan_folder` | - | An overview of the whole working folder |
| `assess_workspace` | - | Project classification |
| `build_project_map` | - | Structural map of the project |
| `write_project_map` | `responsibilities` | Writes `PROJECT_MAP.md` |
| `write_doc` | `doc`, `content` | Writes a managed document |
| `read_doc` | `doc`, [`offset`], [`limit`] | Reads a managed document |

### Choosing an editing tool

| Situation | Tool |
| --- | --- |
| A new file or a file ≤ 100 lines | `propose_file` with the full content |
| A targeted edit in a file > 100 lines | `apply_patch` with exact anchors |
| 3+ edits in a large file | Several sequential `apply_patch` calls |
| A full rewrite of a large file | `propose_file` after a full read |
| Appending to the end of a file | `apply_patch` with the `<END>` anchor |

## Backups and rollback

| Tool | Arguments | What it does |
| --- | --- | --- |
| `create_backup` | `path`, [`note`] | A snapshot of one file |
| `restore_backup` | `path`, [`version`] | Restores a file from a backup |
| `show_history` | `path` | The backup history of a file |
| `snapshot_all` | [`note`] | A snapshot of the whole project |
| `list_snapshots` | - | List of snapshots |
| `restore_all` | `snapshot_id` | A full rollback of the project |

## Execution

| Tool | Arguments | What it does |
| --- | --- | --- |
| `run_test` | `code` or `path` | Runs a test in isolation |
| `run_code` | `code` or `path` | Runs arbitrary code |

Both work in a sandbox. The isolation profile is determined by the employee's
settings; dangerous commands go through the confirmation gate.

## Working folder

| Tool | Arguments | What it does |
| --- | --- | --- |
| `current_workspace` | - | The current folder, single-file mode |
| `set_workspace` | `path` | Selecting the working folder |
| `set_target_file` | `file_path` | Single-file mode |
| `current_install` | - | The installation root and the `apps/` folder |
| `list_recent_workspaces` | - | Recent folders |

## Delegation

| Tool | Arguments | What it does |
| --- | --- | --- |
| `spawn_agent` | `agent_slug`, `request`, [`background`] | Launches a subagent |
| `subagent_status` | `run_id` / `root_run_id` | The state of a run |
| `subagent_result` | `run_id`, [`wait_seconds`] | The result of a finished run |
| `read_subagent_state` | `run_id`, [`section`] | The subagent's journal |
| `read_subagent_thread` | `run_id`, [`mode`] | The subagent's conversation |
| `resume_subagent` | `run_id`, [`request`] | Continuing a run |
| `cancel_subagent` | `run_id`, [`cascade`] | Stopping a run |
| `sleep` | `seconds`, [`until`] | Waiting for an event |
| `ask_parent` | `question`, [`options`] | A question to the parent from a subagent |
| `answer_child` | `run_id`, `answer` | An answer to a subagent |
| `verify_result` | `run_id`, `criteria` | Verification of a result by the verifier |
| `invoke_assistant` | assistant + request | A single assistant call |

## Memory

| Tool | Arguments | What it does |
| --- | --- | --- |
| `get_personal_memory` | [`scope`] | Reads personal memory |
| `set_personal_memory` | `content`, [`scope`], [`mode`] | Writes personal memory |
| `list_personal_memory` | - | List of memory scopes |
| `memory_status` | - | Declared working-memory levels |
| `memory_read` | `level` | Reads a level |
| `memory_append` | `level`, `row`/`text` | Appends a record |
| `memory_search` | `level`, `query` | Searches a level |
| `memory_rotate` | `level` | Archives the older part |

## Task journal

| Tool | Arguments | What it does |
| --- | --- | --- |
| `task_state_init` | `task`, [`plan`], [`architecture`] | Opens a task journal |
| `task_state_read` | [`compact`] | Reads the journal |
| `task_state_update` | `section`, `content` | Updates a section |
| `task_state_mark_step` | `step_id`, [`status`], [`verification`] | Marks a step |
| `task_state_clear` | - | Archives the task |

## Knowledge

| Tool | Arguments | What it does |
| --- | --- | --- |
| `rag_search` | `slug`, `query`, [`top_k`] | Search in a knowledge base |
| `rag_get_chunks` | `slug`, `chunk_ids` / `source`+`chunk_indices` | Fetches neighbouring fragments |
| `list_rag_bases` | - | List of available bases |
| `list_skills_library` | - | List of skills |
| `get_skill_folder` | `skill_id` | The skill's folder |
| `get_skill_prompt` | `skill_id` | The skill's instructions |
| `get_skill_file` | `skill_id`, `filename` | A file of the skill |

## Documents

| Tool | Arguments | What it does |
| --- | --- | --- |
| `read_document` | `path` (absolute) | Text extraction from PDF/DOCX/PPTX/XLSX |
| `read_thread_file` | `file_name`, [`offset`], [`limit`] | Reading a dialog attachment |
| `list_thread_files` | - | List of dialog attachments |
| `extract_document_images` | `path`/`file_name`, [`ocr`] | Extracting images from a document |
| `analyze_image` | `images`, [`prompt`] | Image analysis |
| `generate_image` | `prompt`, [`output_path`] | Image generation |

## Web

| Tool | Arguments | What it does |
| --- | --- | --- |
| `web_search` | `query`, [`allowed_domains`], [`instructions`] | Internet search |
| `url_fetch` | page + instructions | Loading a page as Markdown |

## Dialogs

| Tool | Arguments | What it does |
| --- | --- | --- |
| `get_history_index` | [`start`], [`limit`] | History index |
| `get_history_messages` | `indices` | Messages by index |
| `search_in_threads` | `query`, [`thread_id`], [`scope`] | Search across dialogs |
| `list_threads` | [`limit`], [`offset`] | List of dialogs |
| `read_thread` | [`thread_id`], [`offset`] | Reading a dialog |

## Connectors

| Tool | What it does |
| --- | --- |
| `ghr_*` | GitHub REST: repositories, files, commits, tags |
| `ssh_*` | SSH/SFTP: commands, files, directories |
| `mcp_*` | MCP servers: list tools, call a tool |

## Related sections

- [DevAgent](dev-agent.md)
- [Delegation](delegation.md)
- [Memory](memory.md)
- [Sandbox](../operations/sandbox.md)
