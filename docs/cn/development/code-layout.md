---
type: Reference
language: cn
title: 代码结构
description: SagaAI 每个包里有什么 - 各目录和关键模块的用途。
tags: [code, layout, reference]
---

# 代码结构

[Русский](../../ru/development/code-layout.md) · [English](../../en/development/code-layout.md) · [中文](code-layout.md)

完整的文件地图见 [PROJECT_MAP.md](../../../PROJECT_MAP.md)。这里讲的是几个大块的用途。

## 顶层

| 路径 | 用途 |
| --- | --- |
| `app.py` | Streamlit 入口 |
| `core/` | 不依赖 Streamlit 的业务逻辑 |
| `ui/` | 界面页面 |
| `server/` | HTTP API（FastAPI） |
| `sagaai/` | 命令行工具 |
| `storage/` | ORM 模型、仓储、迁移 |
| `dev_agent/` | 智能体循环和工具 |
| `defaults/` | 随包提供的数据：提示、本地化、服务 |
| `langs/` | 旧版本地化（兼容） |
| `services/` | 旧版服务定义 |
| `tests/` | 测试集 |
| `scripts/` | 维护脚本 |
| `migrations/` | Alembic 修订 |
| `keys/` | 公开签名密钥 |

## `core/`

| 模块组 | 用途 |
| --- | --- |
| `api_*` | 面向模型提供商的 HTTP 客户端 |
| `orchestrator_*` | 员工：配置、提示、文件夹、迁移 |
| `assistant_*` | 助手 |
| `gateway/` | 传输无关的内核 |
| `orchestration/` | 运行、委派、限额 |
| `sandbox/` | 隔离配置（profile）和提供者 |
| `marketplace/` | 实体目录 |
| `schedules/` | 计划任务与调度器 |
| `rag*.py` | 知识库 |
| `connectors.py`, `ssh_*`, `github_*`, `mcp_*` | 连接 |
| `config.py`, `paths.py`, `defaults.py` | 配置与路径 |
| `crypto.py`, `auth.py`, `signing.py` | 加密、访问、签名 |
| `i18n.py` | 本地化 |
| `updater*.py` | 更新 |
| `statistics.py` | token 统计 |
| `personal_memory.py`, `memory_profile.py` | 记忆 |

## `dev_agent/`

| 模块 | 用途 |
| --- | --- |
| `agent_loop.py` | 智能体的步骤循环 |
| `universal_agent.py` | 通用执行者 |
| `tool_executor.py`, `tool_registry.py` | 工具调度器 |
| `system_prompt.md` | DevAgent 的系统提示 |
| `task_state.py` | 任务日志 |
| `safe_writer.py`, `backup_manager.py` | 文件写入与备份 |
| `sandbox_*.py` | 沙箱集成 |
| `transcript.py` | 转录 |
| `workspace_*.py` | 工作文件夹绑定 |

## `ui/`

| 路径 | 用途 |
| --- | --- |
| `app.py` | 导航、侧边栏、页面分发 |
| `pages/` | 一个页面一个模块 |
| `pages/orchestrator_*.py` | 员工聊天与设置 |
| `components/` | 公共组件 |

## `server/`

| 路径 | 用途 |
| --- | --- |
| `app.py` | 应用创建、生命周期 |
| `routes/` | 按组划分的路由 |
| `auth.py` | Bearer 令牌校验 |
| `schemas.py` | 请求与响应模型 |
| `errors.py` | 错误信封 |
| `middleware.py` | 请求 id、日志、`Host` 防护 |
| `instance_lock.py` | 实例锁 |

## `sagaai/`

| 路径 | 用途 |
| --- | --- |
| `cli.py` | 参数解析与命令注册表 |
| `commands/` | 一个命令一个模块 |
| `console.py` | 输出格式化 |
| `exit_codes.py` | 返回码 |

## `defaults/`

| 路径 | 内容 |
| --- | --- |
| `orchestrators/` | 带提示和说明的内置员工 |
| `assistants/` | 内置助手 |
| `langs/` | 界面和手册的本地化 |
| `services/` | 模型提供商的定义 |
| `connectors/mcp/` | MCP 服务器预设 |
| `skills/` | 内置技能 |
| `rag_bases/` | 内置知识库 |
| `apps/AGENT.md` | 新项目文件夹用的说明 |

## 放置规则

- 新的界面页面 - 在 `ui/pages/` 中新建一个模块。
- 新命令 - 在 `sagaai/commands/` 中新建一个模块，遵循 `SUMMARY`/`DESCRIPTION`/`register`/`execute` 契约。
- 新的路由组 - 在 `server/routes/` 中新建一个模块。
- 业务逻辑写在 `core/` 中，不要写在 `ui/` 或 `server/` 中。

## 相关章节

- [架构](architecture.md)
- [测试](testing.md)
- [PROJECT_MAP.md](../../../PROJECT_MAP.md)
