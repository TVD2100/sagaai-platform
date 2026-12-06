---
type: Reference
language: cn
title: 集成
description: SagaAI 的外部服务连接器（connector）- MCP、SSH/SFTP、GitHub REST。
tags: [integrations, connectors, mcp, ssh, github]
---

# 集成

[Русский](../../ru/integrations/index.md) · [English](../../en/integrations/index.md) · [中文](index.md)

连接器（connector）是保存下来的、指向外部服务的连接。密钥用安装的加密密钥加密，并且永远不会在界面中显示。

## 页面

- [连接器](connectors.md) - 通用模型、三个选项卡、连接记忆。
- [MCP 服务器](mcp.md) - 本地 stdio 和远程 HTTP、预设。
- [SSH 与 SFTP](ssh.md) - 远程服务器上的命令和文件。
- [GitHub](github.md) - 通过 REST 操作仓库、文件、提交。

## 支持的服务

| 服务 | 传输方式 | 提供什么 |
| --- | --- | --- |
| MCP（stdio） | 本地进程 | MCP 服务器的工具 |
| MCP（HTTP） | 远程 endpoint | MCP 服务器的工具 |
| SSH/SFTP | SSH 连接 | 服务器上的命令和文件 |
| GitHub REST | HTTPS API | 仓库、文件、提交、标签 |

## 如何启用

1. 创建连接并填写凭据。
2. 测试连接。
3. 向需要的员工开放它。

智能体只能看到已向它开放的连接。

## 安全

- 令牌和密钥都会加密。
- 每个连接都有一个智能体记忆文件 - 记录关于服务器和限额的笔记，**不含密钥**。
- 写操作（修改文件、提交）需要通过危险命令确认关卡。

详见：[安全](../operations/security.md)。
