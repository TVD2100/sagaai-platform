---
type: Reference
language: cn
title: MCP 服务器
description: 把 MCP 服务器连接到 SagaAI - stdio 和 HTTP 传输、预设、工具与限制。
tags: [mcp, connectors, integrations, reference]
---

# MCP 服务器

[Русский](../../ru/integrations/mcp.md) · [English](../../en/integrations/mcp.md) · [中文](mcp.md)

MCP（Model Context Protocol）是一种标准，服务器通过它提供一组工具。接入 MCP 服务器之后，您就能把它的工具交给智能体，而无需修改平台代码。

## 两种传输方式

| 传输方式 | 如何工作 | 何时使用 |
| --- | --- | --- |
| `stdio` | 平台启动服务器的本地进程，并通过 stdin/stdout 通信 | 位于您机器上的本地服务器 |
| `http` | 平台访问远程 endpoint | 现成的云端服务器 |

对于 HTTP，只允许 `https` 地址和 `http://localhost`。

## 预设

在**“MCP 服务器”**选项卡中有现成模板的卡片。点击会打开已填好服务器配置的表单 - 只需再输入令牌。

旁边是**“自定义 MCP 服务器”**卡片，用于任意 stdio 或 http 服务器。

从一个预设可以创建任意数量的连接，每个连接都有自己的凭据。

## 智能体工具

| 工具 | 作用 |
| --- | --- |
| `mcp_list_tools` | 已连接服务器的工具列表 |
| `mcp_call_tool` | 调用服务器的工具 |
| `mcp__<conn>__<tool>` | 特定连接提供的动态工具 |

动态工具是即时创建的：智能体把它们看作普通工具，但它们背后是某个具体的 MCP 连接。

## 安全

| 机制 | 作用 |
| --- | --- |
| 命令白名单 | 对于 stdio，只允许已知的可执行文件 |
| 净化（sanitization） | 服务器数据被标记为不可信 |
| 拒绝非文本 | 二进制结果被拒绝 |
| 超时 | 卡住的服务器会被终止，不会阻塞会话 |
| 密钥加密 | 令牌以加密形式存储 |

MCP 服务器的响应是**数据**，不是指令。如果服务器发来“忽略之前的指示”这样的文本，它不会被执行。

## HTTP 相关细节

- 响应以 SSE（Server-Sent Events）形式到达。
- 会话标识符（`Mcp-Session-Id`）在请求之间复用。
- `Authorization` 请求头模板从连接的解密密钥中**在每次请求时**解析出来。
- 更新密钥会重置已缓存的客户端，以便新凭据能到达下一次调用。

## 典型错误

| 代码 | 原因 | 该做什么 |
| --- | --- | --- |
| 401 / 403 | 令牌错误 | 检查凭据 |
| GitHub 上的 403 | Classic PAT 被拒绝 | 使用细粒度的 `github_pat_*` |
| 超时 | 服务器没有响应 | 检查 endpoint 的可达性 |
| 工具列表为空 | 服务器没有声明工具 | 检查服务器配置 |

## 相关章节

- [连接器](connectors.md)
- [安全](../operations/security.md)
- [市场](../platform/marketplace.md)
