---
okf_version: "0.3"
type: Reference
language: cn
title: SagaAI 文档
description: SagaAI 平台的完整技术指南：从安装到内部实现。
license: PolyForm-Noncommercial-1.0.0
tags: [sagaai, documentation, index]
---

# SagaAI 文档

[Русский](../ru/index.md) · [English](../en/index.md) · [中文](index.md)

本目录是 SagaAI 平台的完整指南：如何安装它，如何使用每个子系统，它在内部是如何实现的，以及出问题时该怎么办。

文档采用 **Open Knowledge Format** 格式组织：一个文件对应一个主题，每个目录都以 `index.md` 开头，主题之间的关联由普通 markdown 链接给出。该格式与工具无关：文件可以在 GitHub、任何编辑器中以及由任何智能体（agent）读取。

## 从哪里开始

| 如果您... | 从这里开始 |
| --- | --- |
| 从未启动过 SagaAI | [安装](getting-started/installation.md)，然后[首次启动](getting-started/first-run.md) |
| 想了解平台能做什么 | [平台概览](platform/index.md) |
| 正在配置 AI 员工团队 | [员工](platform/orchestrators.md) |
| 与 DevAgent 一起处理代码 | [DevAgent](agents/dev-agent.md) |
| 把平台接入自己的系统 | [HTTP API](api/http-api.md) 或[命令行](api/cli.md) |
| 管理安装实例 | [配置](operations/configuration.md)、[安全](operations/security.md) |
| 开发平台本身 | [架构](development/architecture.md)、[测试](development/testing.md) |

## 章节

### [入门](getting-started/index.md)
安装、首次启动、第一个员工、模型提供商（provider）配置。

### [平台](platform/index.md)
面向用户的子系统：聊天、助手、员工、计划任务、市场、统计、界面。

### [智能体](agents/index.md)
DevAgent：它如何规划、修改代码、测试；委派给子智能体（subagent）；三种记忆存储；任务日志（task journal）。

### [知识](knowledge/index.md)
知识库（RAG）、技能库、文档内容提取。

### [集成](integrations/index.md)
外部服务连接器（connector）：MCP、SSH/SFTP、GitHub REST。

### [API 与命令行](api/index.md)
HTTP API v1（17 个路由）、身份验证、错误码、命令行工具 `sagaai`。

### [运维](operations/index.md)
配置、数据布局、备份、更新、安全、沙箱（sandbox）、故障排查。

### [开发](development/index.md)
架构、代码结构、测试、持续集成、版本发布。

## 本指南的约定

- **命令**均针对 POSIX shell 给出。在 Windows 上请使用 PowerShell；环境变量的语法不同（`$env:NAME = "value"`）。
- **路径**均相对于仓库副本的根目录。
- **`DATA_DIR`**：平台的数据目录。默认是安装根目录；详情见[数据布局](operations/data-layout.md)一节。
- 文档的**版本**与 `core/version.py` 中的平台版本一致。
- **“员工”**即编排器（`orchestrator`）：带角色的自主智能体。**“助手”**即 `assistant`：没有工具循环的聊天配置。

## 仓库根目录的相关文档

- [README.md](../../README.md)：项目的简要展示。
- [ARCHITECTURE.md](../../ARCHITECTURE.md)：详细的架构说明。
- [AGENT.md](../../AGENT.md)：面向开发型智能体的约定与限制。
- [SECURITY.md](../../SECURITY.md)：安全策略与漏洞报告流程。
- [PROJECT_MAP.md](../../PROJECT_MAP.md)：项目文件地图。
