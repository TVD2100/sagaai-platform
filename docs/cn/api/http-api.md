---
type: Reference
language: cn
title: HTTP API v1
description: SagaAI HTTP API 参考 - 启动服务器、17 条路由、请求和响应模式、行为。
tags: [api, http, rest, reference]
---

# HTTP API v1

[Русский](../../ru/api/http-api.md) · [English](../../en/api/http-api.md) · [中文](http-api.md)

HTTP API 复现了聊天页面的能力：员工和助手列表、启动对话、带长等待的轮询运行、取消、读取消息。

## 启动

```bash
# через консоль (холодный старт + запуск)
sagaai serve
sagaai serve --host 0.0.0.0 --port 8765 --allow-remote

# напрямую
python3 -m core.gateway_launcher
```

| 参数 | 默认值 |
| --- | --- |
| 主机 | `127.0.0.1` |
| 端口 | `8765` |
| 工作进程 | **1**（硬编码） |
| 交互式文档 | 关闭；`/openapi.json` 可用 |

### 启动要求

| 检查 | 失败时的行为 |
| --- | --- |
| API 已启用 | 拒绝，代码 2 |
| 存在有效令牌 | 拒绝，代码 2 |
| 非 loopback 绑定已确认 | 拒绝，代码 2 |
| `uvicorn` 已安装 | 拒绝，代码 2 |
| 实例锁空闲 | 拒绝，代码 3 |

**单进程不是任性。** 运行注册表、准入池、通知信箱和取消标志都存放在进程内存中。第二个进程会带来无法到达运行的取消、翻倍的限额以及永远不会进入终态的状态--而且这一切都不会报任何错误。

## 前缀

- `/v1` - 数据路由。
- `/health`、`/ready`、`/version` - 无前缀。

## 路由

### 服务类

| 方法 | 路径 | 用途 |
| --- | --- | --- |
| GET | `/health` | 来自内存的存活检查；不打开数据库 |
| GET | `/ready` | 就绪检查；schema 未应用时返回 503 |
| GET | `/version` | 平台版本和 API 契约版本 |

`/ready` 在失败时返回 **503** 和 `Retry-After: 5` 响应头，响应体包含 `missing`（缺少什么）和 `hint`（该做什么）。

### 员工与助手

| 方法 | 路径 | 用途 |
| --- | --- | --- |
| GET | `/v1/agents` | 令牌可访问的员工 |
| GET | `/v1/agents/{slug}` | 单个员工；`?with_prompt=true` 时包含提示 |
| GET | `/v1/assistants` | 所有助手 |
| GET | `/v1/assistants/{assistant_id}` | 单个助手 |

### 对话

| 方法 | 路径 | 响应 | 用途 |
| --- | --- | --- | --- |
| POST | `/v1/dialogs` | **202** | 启动对话 |
| POST | `/v1/dialogs/{run_id}/messages` | **202** | 添加消息并执行一个步骤 |

### 运行

| 方法 | 路径 | 响应 | 用途 |
| --- | --- | --- | --- |
| GET | `/v1/runs/{run_id}` | 200 | 状态；`?wait=` 用于长轮询 |
| GET | `/v1/runs` | 200 | 最近的运行 |
| POST | `/v1/runs/{run_id}/cancel` | **202** | 请求取消 |
| POST | `/v1/runs/{run_id}/confirm` | **202** | 允许或禁止某个操作 |
| POST | `/v1/runs/{run_id}/answer` | **202** | 回答智能体的问题 |

### 会话

| 方法 | 路径 | 用途 |
| --- | --- | --- |
| GET | `/v1/threads` | 对话分页 |
| GET | `/v1/threads/{thread_id}` | 对话的消息窗口 |
| GET | `/v1/search` | 按消息搜索 |

**没有流式路由。** 所有响应都是完全序列化的 JSON；异步工作通过 202 + 轮询的模式来模拟。

## POST `/v1/dialogs`

### 请求体

| 字段 | 类型 | 必填 | 默认值 | 含义 |
| --- | --- | --- | --- | --- |
| `agent_slug` | string | **是** | - | 员工 |
| `message` | string | **是** | - | 第一个任务的文本 |
| `workspace` | string | 否 | `""` | 项目的绝对路径 |
| `target_file` | string | 否 | `""` | 单文件模式下的文件 |
| `thread_id` | string | 否 | `""` | 继续已有对话 |
| `title` | string | 否 | `""` | 新对话的标题 |
| `mode` | string | 否 | `auto` | `auto` 或 `step` |
| `web_search` | bool | 否 | `false` | 启用网络搜索 |
| `safety` | bool | 否 | `true` | prompt-injection 防护 |
| `auto_apply` | bool \| null | 否 | `null` | `null` = 取自员工卡片 |
| `max_steps` | int | 否 | `0` | `0` = 员工的限额 |
| `deadline_seconds` | int | 否 | `0` | `0` → 3600 |
| `budget_tokens` | int | 否 | `0` | `0` → 2 000 000 |
| `file_context` | string | 否 | `""` | 文本形式的文件内容 |
| `file_name` | string | 否 | `""` | 该文件的名称 |

未知字段**会被静默丢弃**：新客户端不应该在旧服务器上崩溃。

`workspace` 必须以 `/` 开头。违反时返回 **400** `invalid_request`。

### 响应 202

| 字段 | 含义 |
| --- | --- |
| `run_id` | 用于轮询的运行标识符 |
| `thread_id` | 对话标识符 |
| `status` | 初始状态（`running`） |
| `agent_slug`, `workspace`, `mode` | 请求的回显 |
| `created_at` | ISO-8601 UTC |
| `poll_after_ms` | 距首次轮询的建议间隔（2000） |
| `links` | `self`、`cancel`；`events` 恒为 `null` |

`Location` 响应头指向运行路由。

## GET `/v1/runs/{run_id}`

`?wait=` 设置长轮询；该值**会被截断到 25 秒**。

### 响应字段

| 字段 | 含义 |
| --- | --- |
| `run_id`, `root_run_id`, `parent_run_id`, `thread_id` | 标识符 |
| `agent_slug` | 员工 |
| `status` | `running`、`done`、`failed`、`cancelled` 或某个等待阶段 |
| `stop_reason`, `error_code`, `summary` | 结果 |
| `steps_used` | 步数 |
| `tokens_used` | `{"in", "out", "cache"}` |
| `artifacts` | 产生的文件 |
| `depth`, `background` | 在树中的位置 |
| `live` | `false` = 记录是从存储中恢复的，并不存在于当前进程 |
| `heartbeat_age_s`, `stale_reason` | 非活动运行的新鲜度 |
| `pending_input` | 调用方需要提供什么 |
| `created_at`, `terminal`, `waited_ms` | 服务字段 |

### 状态

| 状态 | 含义 |
| --- | --- |
| `running` | 正在执行 |
| `done` | 成功完成 |
| `failed` | 出错 |
| `cancelled` | 已取消 |
| `awaiting_input` | 等待问题的回答 |
| `awaiting_user` | 等待用户 |
| `awaiting_approval` | 等待计划或操作的批准 |

### `pending_input`

| 字段 | 含义 |
| --- | --- |
| `kind` | `plan_approval`、`confirmation`、`sanitized`、`question`、`unfinished` |
| `tool`, `args`, `reasons`, `code` | 被暂停操作的参数 |
| `question` | 智能体的问题 |
| `plan` | 计划文本 |

## POST `/v1/runs/{run_id}/confirm`

| 字段 | 类型 | 含义 |
| --- | --- | --- |
| `decision` | string | **是**，恰好为 `allow` 或 `deny` |
| `ttl_seconds` | int | 0…3600，默认 0 |

决定取自**服务器端**的 `pending_input`，而不是请求体：客户端无法确认服务器并未暂停的操作。

如果运行不在等待确认 - **409** `nothing_to_confirm`。

## POST `/v1/runs/{run_id}/cancel`

请求体可选。`cascade` 默认为 **`true`** - 子级运行也会被取消。

## POST `/v1/runs/{run_id}/answer`

| 字段 | 类型 | 含义 |
| --- | --- | --- |
| `answer` | string | **是**，非空 |

回答会返回 `RunOut`。回答让**同一个**任务从停止处继续。

## GET `/v1/threads`

| 参数 | 默认值 |
| --- | --- |
| `slugs` | `""`（全部） |
| `date_from`, `date_to` | `""` |
| `date_field` | `updated` |
| `limit` | 50（1…200） |
| `offset` | 0 |
| `order` | `desc` |

## GET `/v1/threads/{thread_id}`

| 参数 | 默认值 |
| --- | --- |
| `offset` | 0 |
| `limit` | 50（1…200） |
| `include_tool_results` | `false` |

消息中的 `index` 是对话中的**绝对**位置，而不是分页偏移量。

## GET `/v1/search`

| 参数 | 默认值 |
| --- | --- |
| `query` | 必填，至少 1 个字符 |
| `slugs` | `""` |
| `regex` | `false` |
| `include_tool_results` | `false` |
| `max_results` | 20（1…100） |

## 契约的行为事实

| 事实 | 细节 |
| --- | --- |
| 并发的根运行 | **2**；第三个会收到 429 `too_many_runs` |
| 每个对话一个活动运行 | 第二个会收到 409 `run_in_progress` |
| 长轮询 | 不超过 25 秒 |
| `run_id` 格式 | `r_` + 28 个十六进制字符；否则 400 |
| 他人的对话 | **404** 而不是 403 - 防止枚举 |
| `POST /v1/dialogs/{run_id}/messages` | 接受 `run_id`，只对活动运行有效 |
| 运行记录 | 保留 14 天，每小时清理一次 |
| 服务器停止 | 等待 30 秒，然后活动运行被标记为 `interrupted` |

## 示例

```bash
# запуск
curl -sS -X POST http://127.0.0.1:8765/v1/dialogs \
  -H "Authorization: Bearer saga_…" \
  -H "Content-Type: application/json" \
  -d '{"agent_slug": "dev_agent", "message": "Проверь README"}'

# опрос с ожиданием
curl -sS "http://127.0.0.1:8765/v1/runs/r_abc…?wait=20" \
  -H "Authorization: Bearer saga_…"
```

## 相关章节

- [认证](authentication.md)
- [错误](errors.md)
- [控制台](cli.md)
