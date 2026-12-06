---
type: Reference
language: cn
title: API 与控制台
description: HTTP API v1 和命令行工具 sagaai - 路由、认证、错误和命令参考。
tags: [api, cli, reference]
---

# API 与控制台

[Русский](../../ru/api/index.md) · [English](../../en/api/index.md) · [中文](index.md)

平台有三个平等的入口：Web 界面、HTTP API 和命令行工具。前两个共用同一套对话启动契约，因此同一个请求无论走哪种传输方式，响应都一致。

## 页面

- [HTTP API](http-api.md) - 17 条路由、请求和响应模式。
- [认证](authentication.md) - Bearer 令牌、作用域、限流。
- [错误](errors.md) - 错误信封、错误码、HTTP 状态码。
- [控制台 `sagaai`](cli.md) - 命令、标志、返回码。

## 何时使用哪种方式

| 任务 | 传输方式 |
| --- | --- |
| 由人来操作 | Web 界面 |
| 与其他系统集成 | HTTP API |
| 无浏览器的服务器、cron、CI | 控制台 |
| 初始配置与诊断 | 控制台（`sagaai doctor`） |

## 共同内核

所有传输方式都走同一层 `core.gateway`。它既不导入 Streamlit，也不导入 FastAPI 和 pydantic - 因此对话启动的行为一致，而响应的形状由模型声明，而不是按键拼装。

## 相关章节

- [员工](../platform/orchestrators.md)
- [安全](../operations/security.md)
- [配置](../operations/configuration.md)
