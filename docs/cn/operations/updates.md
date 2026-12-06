---
type: Reference
language: cn
title: 平台更新
description: SagaAI 如何自我更新 - 渠道、清单、Ed25519 签名、冷启动、回滚。
tags: [updates, releases, signing, reference]
---

# 平台更新

[Русский](../../ru/operations/updates.md) · [English](../../en/operations/updates.md) · [中文](updates.md)

平台从公开的 GitHub 仓库自我更新，**不需要令牌**，并且**只在冷启动时**进行：正在运行的进程永远不会替换自己的代码。

## 渠道

```
https://raw.githubusercontent.com/TVD2100/sagaai-platform/main
```

这**不是**市场目录 - 市场的地址不同（`.../sagaai-marketplace/main`）。

## 清单

`file_versions.json` 是所有随包发布文件的版本和哈希的唯一来源。

| 包含什么 | 含义 |
| --- | --- |
| `app_version` | 平台版本（与 `core/version.py` 一致） |
| `channel` | 渠道地址 |
| `release_note` | 多语言的发布说明 |
| 包（`units`） | 整体更新的文件组 |
| 逐文件记录 | 每个文件的版本和 sha256 |

## 签名

清单用 **Ed25519** 签名。旁边有 `file_versions.json.sig`，公钥位于 `keys/`。

| 渠道 | 签名策略 |
| --- | --- |
| `stable` | 没有有效签名就**拒绝** |
| `main`（当前） | 警告，并应用更新 |

对清单字节的任何改动都会使现有签名失效 - 因此在重新计算哈希之后要重新生成签名。

## 检查更新

### 通过界面

**设置 → 更新**。显示可用的更新，允许整体或选择性地安装（单个文件、整个代码包）以及回滚。

### 通过控制台

```bash
sagaai update check
sagaai update stage --only core/config.py
sagaai update apply --yes
sagaai update rollback
```

| 命令 | 作用 |
| --- | --- |
| `check` | 把已安装的文件与清单比较 |
| `stage` | 下载变更的文件并校验 sha256 到 `pending/` |
| `apply` | 替换准备好的文件（冷启动） |
| `rollback` | 恢复最近一次应用的运行，或恢复单个文件 |

## 应用

冷启动时的顺序：

1. 读取 `pending.json`。
2. 为每个文件做**备份**。
3. 原子替换。
4. 执行可用性检查。
5. 失败时 - **自动回滚**。

每个文件都会备份，因此部分应用的更新不会让系统陷入不确定状态。

## 平台运行标记

文件 `.dev_agent/running.json` 表明平台正在运行。只要它还有效，`update apply` 和 `backup restore` 就会以代码 **3** 拒绝：在运行中的进程下替换文件是难以排查的故障来源。

## 更新不做什么

- 不覆盖您的数据：`DATA_DIR` 不属于更新集合。
- 不触碰本地例外（变更日志、内部说明）。
- 不会在运行中的进程上应用。
- 不安装市场中的任何内容 - 那是另一套机制。

## 如果更新没有到来

| 症状 | 原因 |
| --- | --- |
| `check` 显示“没有更新” | 版本相同 - 没有更新 |
| `stable` 上出现签名错误 | 清单由另一个密钥签名，或签名已过期 |
| sha256 错误 | 文件下载损坏；请重新执行 `stage` |
| `apply` 以代码 3 拒绝 | 平台正在运行 - 请停止它 |

## 相关章节

- [备份与恢复](backup-restore.md)
- [配置](configuration.md)
- [市场](../platform/marketplace.md) - 另一套更新机制
- [控制台](../api/cli.md)
