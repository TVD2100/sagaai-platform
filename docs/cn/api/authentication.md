---
type: Reference
language: cn
title: API 认证
description: SagaAI 的 Bearer 令牌 - 格式、存储、创建、作用域以及防暴力破解保护。
tags: [api, auth, security, reference]
---

# API 认证

[Русский](../../ru/api/authentication.md) · [English](../../en/api/authentication.md) · [中文](authentication.md)

HTTP API 使用 **Bearer 令牌**。界面密码与 API 无关：这是两个互相独立的机制。

## 令牌格式

| 属性 | 值 |
| --- | --- |
| 方案 | `Authorization: Bearer <token>` - 仅此一种 |
| 前缀 | `saga_` - 便于扫描器发现泄露 |
| 熵 | 32 字节（`secrets.token_urlsafe(32)`） |
| 长度 | 约 47 个字符 |
| 令牌上限 | 每个安装 16 个 |

会被拒绝的情况：没有方案的裸令牌、Basic 认证、放在查询字符串中的令牌。

## 存储

令牌**只以 SHA-256 形式**存储。它无法被解密 - 只能被替换。

| 记录字段 | 值 |
| --- | --- |
| `id` | SHA-256 的前 8 个十六进制字符 - 公开标识符 |
| `sha256` | 令牌的哈希 |
| `slugs` | 作用域；`["*"]` = 所有员工 |
| `created_at`, `expires_at` | 日期 |
| `note` | 您的标记 |

结论：**令牌只显示一次**。如果丢失了 - 请撤销并创建新的。

为什么用哈希而不是加密：拿到数据库和密钥就能还原加密的令牌，而哈希不能。

## 创建令牌

### 通过控制台（推荐用于脚本）

```bash
sagaai token create --scope dev_agent --note "n8n" --expires 2026-12-31
```

该命令会打印标识符、作用域、有效期以及**令牌本身**，并附带现成的 `curl` 行。未知的 slug 只会产生警告，不会拒绝。

### 通过界面

**设置 → 访问权限**。这是唯一写令牌表的进程：两个进程同时写入会互相丢掉对方的密钥。

### 有效期

`--expires YYYY-MM-DD` 会展开到**次日 UTC 午夜**，因此“在当天以内有效”即使令牌是在当天创建的也成立。

## 作用域

| `slugs` 的值 | 允许什么 |
| --- | --- |
| `["*"]` | 所有员工 |
| `["dev_agent", "analyst"]` | 仅列出的员工 |
| `[]` | 什么都不允许 |

作用域之外的员工会返回 **403** `agent_not_allowed`，并带有 `agent_slug` 和 `allowed` 字段。

他人的**对话**会返回 **404** 而不是 403 - 这样就不能通过暴力尝试得知它是否存在。

## 每个请求上的校验

顺序：

1. **限流。** 同一 IP 在 60 秒内失败 10 次 → **429** `too_many_attempts`。
2. 设置和记录的快照（缓存 5 秒）。
3. API 被关闭 → **503** `api_disabled`。是拒绝，而不是放行。
4. 没有任何有效令牌 → **503** `api_not_configured`。同样是拒绝：开启 API 但没有令牌不等于“放所有人进来”。
5. 缺少请求头 → **401** `unauthorized`。
6. 令牌未找到 → **401** `invalid_token`。
7. 已过期 → **401** `token_expired`。
8. 成功 → 身份 `{token_id, slugs, note}`，该 IP 的失败计数被重置。

令牌比较是恒定时间的，会检查**所有**记录，不提前退出。

401 响应带有 `WWW-Authenticate: Bearer realm="sagaai"`：裸的 401 不会告诉客户端该如何认证。

## 撤销

```bash
sagaai token revoke 3f9a1c02
```

撤销在缓存范围内生效 - 最多 5 秒。

## 该机制不保护什么

- **Web 界面**由“访问权限”页面上的密码保护，而不是令牌。
- **API 没有 TLS。** 在非 loopback 绑定时，平台要求确认 `api_allow_remote`，并警告令牌和对话会以明文传输。请在前面放置终止 TLS 的代理。
- **`Host` 限制。** 已启用 DNS-rebinding 防护；在使用通配绑定（`0.0.0.0`）时该检查会被有意关闭。

## 相关章节

- [HTTP API](http-api.md)
- [错误](errors.md)
- [安全](../operations/security.md)
