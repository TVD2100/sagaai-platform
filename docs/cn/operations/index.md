---
type: Reference
language: cn
title: 运维
description: 配置、数据布局、备份、更新、安全、沙箱与故障排查。
tags: [operations, admin, configuration]
---

# 运维

[Русский](../../ru/operations/index.md) · [English](../../en/operations/index.md) · [中文](index.md)

本节面向负责运行中安装的人：数据存放在哪里、如何保存它们、如何限制访问，以及出问题时该怎么做。

## 页面

- [配置](configuration.md) - 所有环境变量和设置键。
- [数据布局](data-layout.md) - 磁盘上什么东西放在哪里。
- [备份与恢复](backup-restore.md) - 快照、恢复、迁移。
- [更新](updates.md) - 渠道、签名、冷启动、回滚。
- [安全](security.md) - 不加修饰的威胁模型。
- [沙箱](sandbox.md) - 隔离配置、确认关卡、限制。
- [故障排查](troubleshooting.md) - 症状 → 原因 → 处理。

## 生产安装检查清单

1. 把数据移出副本：`SAGAAI_DATA_DIR=/var/lib/sagaai`。
2. 把加密密钥与数据库分开保存。
3. 如果端口不只在本机可访问，请启用界面密码。
4. 如果 HTTP API 对外暴露，请在它前面放置 TLS 代理。
5. 配置数据库的定期快照（`sagaai backup create`）。
6. 检查安装：`sagaai doctor --verbose`。

## 相关章节

- [安装](../getting-started/installation.md)
- [模型提供商](../getting-started/providers.md)
