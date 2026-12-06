---
type: Reference
language: cn
title: API 错误
description: SagaAI API 的错误信封 - 响应体格式、错误码、HTTP 状态码和重试规则。
tags: [api, errors, reference]
---

# API 错误

[Русский](../../ru/api/errors.md) · [English](../../en/api/errors.md) · [中文](errors.md)

## 首要规则

**HTTP 状态码描述的是操作。`error_code` 描述的是实际发生了什么。**

因此运行内部的提供商故障会返回 **200** 和 `error_code=provider_error`：调用成功了，工作没有成功。

## 响应体格式

```json
{
  "ok": false,
  "error": "Thread not found",
  "error_code": "thread_not_found",
  "request_id": "req_9f21ab3c7d10",
  "thread_id": "20261206_...",
  "retryable": true
}
```

| 字段 | 含义 |
| --- | --- |
| `ok` | 恒为 `false` |
| `error` | 人类可读的消息 |
| `error_code` | 机器可读的代码 |
| `request_id` | 与服务器日志对应 |
| `retryable` | 只出现在值得重试的代码上 |
| 附加字段 | 细节**被提升到顶层**，而不是嵌在 `details` 里 |

## 响应头

| 代码 | 响应头 |
| --- | --- |
| 带延迟的代码 | `Retry-After: <秒数>` |
| `unauthorized`, `invalid_token`, `token_expired` | `WWW-Authenticate: Bearer realm="sagaai"` |

## 主要代码

### 认证

| 代码 | HTTP | 含义 |
| --- | --- | --- |
| `unauthorized` | 401 | 缺少或损坏的请求头 |
| `invalid_token` | 401 | 令牌与任何记录都不匹配 |
| `token_expired` | 401 | 已过期 |
| `api_disabled` | 503 | API 在设置中被关闭 |
| `api_not_configured` | 503 | API 已启用但没有有效令牌 |
| `too_many_attempts` | 429 | 同一 IP 每分钟失败超过 10 次 |

### 请求

| 代码 | HTTP | 含义 |
| --- | --- | --- |
| `invalid_request` | 400 | 请求体或路径未通过校验 |
| `payload_too_large` | 413 | 请求体超过传输限制 |
| `context_too_large` | 413 | 上下文超出预算 |
| `agent_not_allowed` | 403 | slug 在令牌作用域之外 |
| `unknown_agent` | 404 | 没有该员工 |
| `unknown_assistant` | 404 | 没有该助手 |
| `not_implemented` | 501 | 功能未启用 |

### 运行与对话

| 代码 | HTTP | 含义 |
| --- | --- | --- |
| `thread_not_found` | 404 | 没有该对话**或者**它在作用域之外 |
| `run_not_found` | 404 | 没有该运行，或它不在这个进程中 |
| `not_your_run` | 404 | 属于另一棵树的运行 |
| `run_in_progress` | 409 | 对话中已有活动运行 |
| `too_many_runs` | 429 | 准入池已满（限额 2） |
| `nothing_to_confirm` | 409 | 运行不在等待确认 |
| `nothing_to_answer` | 409 | 运行不在等待回答 |
| `run_already_finished` | 409 | 运行已经结束 |
| `resume_unavailable` | 409 | 无法继续 |
| `resume_chain_limit` | 409 | 继续链已耗尽 |
| `question_limit` | 409 | 提问轮次已耗尽 |
| `too_many_parked` | 429 | 等待中的运行过多 |
| `limit_exceeded` | 429 | 达到委派限额 |

### 基础设施

| 代码 | HTTP | 含义 |
| --- | --- | --- |
| `db_not_ready` | 503 | schema 尚未迁移 |
| `store_unavailable` | 500 | 运行存储不可用 |
| `binding_busy` | 503 | 未能取得工作文件夹的锁 |
| `internal_error` | 500 | 服务器内部错误 |
| `host_not_allowed` | 400 | `Host` 请求头不在允许列表中 |

## 处理器以及与 FastAPI 的差异

| 情形 | 行为 |
| --- | --- |
| 校验错误 | **400** 而不是 422；`input` 字段**会从响应中被移除** |
| 未知路径/方法 | 以通用信封返回 404/405 |
| 未处理的异常 | 500 `internal_error`，**不带堆栈文本** |

422 被有意不使用：许多客户端会把它理解为“服务器坏了”。移除 `input` 字段是为了避免误放进请求体的令牌回显在响应中。

不返回堆栈，是因为它包含路径、SQL 和配置片段。完整的异常会连同 `request_id` 一起写入日志。

## 模型提供商的错误

这些代码不是作为 HTTP 响应到达的，而是在运行内部--出现在 `error_code` 和 `summary` 中：

| 代码 | 含义 |
| --- | --- |
| `api_key_missing` | 未设置提供商的密钥 |
| `provider_http_error` | 提供商返回非 200 |
| `provider_response_error` | 200，但 `status=failed` |
| `provider_truncated` | 预算花在推理上，没有可见的回答 |
| `request_timeout` | 请求超时 |
| `network_error` | DNS、连接被拒、网关 502/503/504 |
| `context_window_exceeded` | 即使在丢弃历史之后负载仍然放不下 |

## 重试策略

| 类别 | 是否重试 |
| --- | --- |
| `request_timeout`, `network_error` | 是，最多 3 次尝试，间隔 30 秒 |
| 带 4xx 的 `provider_http_error` | 否 |
| 带 500 的 `provider_http_error` | 否 |
| 带 502/503/504 的 `provider_http_error` | 是 - 请求没有到达模型 |
| 响应体中的 `retryable: true` | 是 |

## 相关章节

- [HTTP API](http-api.md)
- [认证](authentication.md)
- [故障排查](../operations/troubleshooting.md)
