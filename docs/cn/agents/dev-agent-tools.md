---
type: Reference
language: cn
title: DevAgent 工具
description: 智能体工具参考 - 读取、修改、搜索、执行代码、委派、记忆、文档。
tags: [devagent, tools, reference]
---

# DevAgent 工具

[Русский](../../ru/agents/dev-agent-tools.md) · [English](../../en/agents/dev-agent-tools.md) · [中文](dev-agent-tools.md)

本参考介绍智能体在系统提示（system prompt）中看到的工具。调用以围栏 JSON 块（fenced JSON block）形式书写：

```json
{"tool": "read_file", "args": {"path": "README.md"}}
```

多个互相独立的调用可以合并成一个批次（batch）。

## 文件与代码

| 工具 | 参数 | 作用 |
| --- | --- | --- |
| `read_file` | `path`, [`offset`], [`limit`] | 完整读取文件或读取一个窗口 |
| `list_files` | [`subdir`], [`max_depth`] | 列出目录内容 |
| `propose_file` | `path`, `content` | 完整写入文件 |
| `apply_patch` | `path`, `edits` | 按锚点进行定点替换 |
| `verify_file` | `path`, [`expected_substrings`] | 回读文件并校验内容 |
| `search_in_files` | `query`, [`regex`], [`subdir`], [`extensions`] | 在项目文本中搜索 |
| `scan_folder` | - | 整体浏览工作文件夹 |
| `assess_workspace` | - | 对项目进行分类 |
| `build_project_map` | - | 项目的结构化地图 |
| `write_project_map` | `responsibilities` | 写入 `PROJECT_MAP.md` |
| `write_doc` | `doc`, `content` | 写入受管文档 |
| `read_doc` | `doc`, [`offset`], [`limit`] | 读取受管文档 |

### 修改工具的选择

| 情形 | 工具 |
| --- | --- |
| 新文件或不超过 100 行的文件 | 带完整内容的 `propose_file` |
| 超过 100 行的文件中的定点修改 | 带精确锚点的 `apply_patch` |
| 大文件中的 3 处以上修改 | 多次连续的 `apply_patch` |
| 大文件的完整重写 | 完整读取后使用 `propose_file` |
| 在文件末尾追加 | 使用 `<END>` 锚点的 `apply_patch` |

## 备份与回滚

| 工具 | 参数 | 作用 |
| --- | --- | --- |
| `create_backup` | `path`, [`note`] | 单个文件的快照 |
| `restore_backup` | `path`, [`version`] | 从备份恢复文件 |
| `show_history` | `path` | 文件的备份历史 |
| `snapshot_all` | [`note`] | 整个项目的快照 |
| `list_snapshots` | - | 快照列表 |
| `restore_all` | `snapshot_id` | 项目的完整回滚 |

## 执行

| 工具 | 参数 | 作用 |
| --- | --- | --- |
| `run_test` | `code` 或 `path` | 在隔离环境中运行测试 |
| `run_code` | `code` 或 `path` | 运行任意代码 |

两者都在沙箱中运行。隔离配置由员工的设置决定；危险命令需要通过确认关卡。

## 工作文件夹

| 工具 | 参数 | 作用 |
| --- | --- | --- |
| `current_workspace` | - | 当前文件夹、单文件模式 |
| `set_workspace` | `path` | 选择工作文件夹 |
| `set_target_file` | `file_path` | 单文件模式 |
| `current_install` | - | 安装根目录和 `apps/` 文件夹 |
| `list_recent_workspaces` | - | 最近的文件夹 |

## 委派

| 工具 | 参数 | 作用 |
| --- | --- | --- |
| `spawn_agent` | `agent_slug`, `request`, [`background`] | 启动子智能体 |
| `subagent_status` | `run_id` / `root_run_id` | 运行状态 |
| `subagent_result` | `run_id`, [`wait_seconds`] | 已完成的运行结果 |
| `read_subagent_state` | `run_id`, [`section`] | 子智能体的日志 |
| `read_subagent_thread` | `run_id`, [`mode`] | 子智能体的往来消息 |
| `resume_subagent` | `run_id`, [`request`] | 继续运行 |
| `cancel_subagent` | `run_id`, [`cascade`] | 停止运行 |
| `sleep` | `seconds`, [`until`] | 等待事件 |
| `ask_parent` | `question`, [`options`] | 子智能体向父级提问 |
| `answer_child` | `run_id`, `answer` | 回答子智能体 |
| `verify_result` | `run_id`, `criteria` | 由验证器检查结果 |
| `invoke_assistant` | 助手 + 请求 | 一次助手调用 |

## 记忆

| 工具 | 参数 | 作用 |
| --- | --- | --- |
| `get_personal_memory` | [`scope`] | 读取个人记忆 |
| `set_personal_memory` | `content`, [`scope`], [`mode`] | 写入个人记忆 |
| `list_personal_memory` | - | 记忆区域列表 |
| `memory_status` | - | 已声明的记忆层级 |
| `memory_read` | `level` | 读取层级内容 |
| `memory_append` | `level`, `row`/`text` | 追加一条记录 |
| `memory_search` | `level`, `query` | 在层级内搜索 |
| `memory_rotate` | `level` | 归档旧的部分 |

## 任务日志

| 工具 | 参数 | 作用 |
| --- | --- | --- |
| `task_state_init` | `task`, [`plan`], [`architecture`] | 开启任务日志 |
| `task_state_read` | [`compact`] | 读取日志 |
| `task_state_update` | `section`, `content` | 更新某一章节 |
| `task_state_mark_step` | `step_id`, [`status`], [`verification`] | 标记步骤 |
| `task_state_clear` | - | 归档任务 |

## 知识

| 工具 | 参数 | 作用 |
| --- | --- | --- |
| `rag_search` | `slug`, `query`, [`top_k`] | 在知识库（RAG）中搜索 |
| `rag_get_chunks` | `slug`, `chunk_ids` / `source`+`chunk_indices` | 补充相邻片段 |
| `list_rag_bases` | - | 可用知识库列表 |
| `list_skills_library` | - | 技能列表 |
| `get_skill_folder` | `skill_id` | 技能文件夹 |
| `get_skill_prompt` | `skill_id` | 技能说明 |
| `get_skill_file` | `skill_id`, `filename` | 技能文件 |

## 文档

| 工具 | 参数 | 作用 |
| --- | --- | --- |
| `read_document` | `path`（绝对路径） | 从 PDF/DOCX/PPTX/XLSX 中提取文本 |
| `read_thread_file` | `file_name`, [`offset`], [`limit`] | 读取对话附件 |
| `list_thread_files` | - | 对话附件列表 |
| `extract_document_images` | `path`/`file_name`, [`ocr`] | 从文档中提取图片 |
| `analyze_image` | `images`, [`prompt`] | 分析图像 |
| `generate_image` | `prompt`, [`output_path`] | 生成图像 |

## 网络

| 工具 | 参数 | 作用 |
| --- | --- | --- |
| `web_search` | `query`, [`allowed_domains`], [`instructions`] | 在互联网上搜索 |
| `url_fetch` | 页面 + 说明 | 将页面加载为 Markdown |

## 对话

| 工具 | 参数 | 作用 |
| --- | --- | --- |
| `get_history_index` | [`start`], [`limit`] | 历史索引 |
| `get_history_messages` | `indices` | 按索引取消息 |
| `search_in_threads` | `query`, [`thread_id`], [`scope`] | 在对话中搜索 |
| `list_threads` | [`limit`], [`offset`] | 对话列表 |
| `read_thread` | [`thread_id`], [`offset`] | 读取对话 |

## 连接器

| 工具 | 作用 |
| --- | --- |
| `ghr_*` | GitHub REST：仓库、文件、提交、标签 |
| `ssh_*` | SSH/SFTP：命令、文件、目录 |
| `mcp_*` | MCP 服务器：工具列表、调用工具 |

## 相关章节

- [DevAgent](dev-agent.md)
- [委派](delegation.md)
- [记忆](memory.md)
- [沙箱](../operations/sandbox.md)
