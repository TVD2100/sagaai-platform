---
type: Reference
language: cn
title: SSH 与 SFTP
description: 从 SagaAI 连接远程服务器 - 执行命令、读取和写入文件。
tags: [ssh, sftp, integrations, reference]
---

# SSH 与 SFTP

[Русский](../../ru/integrations/ssh.md) · [English](../../en/integrations/ssh.md) · [中文](ssh.md)

SSH 连接让智能体可以访问远程服务器：执行命令并处理文件。

## 要求

依赖组 `ssh`（`paramiko`）。它是延迟导入的：没有它，平台的其余功能仍然正常工作。

## 创建连接

**设置 → 连接器 → 通用服务 → SSH**。填写：

| 字段 | 指定什么 |
| --- | --- |
| 名称 | 连接的名称 |
| 主机 | 服务器地址 |
| 端口 | SSH 端口（通常是 22） |
| 用户 | 账号 |
| 密码或密钥 | 认证方式 |

保存之后请点击连接测试。

## 工具

| 工具 | 参数 | 作用 |
| --- | --- | --- |
| `ssh_exec` | `connector_id`, `command`, [`timeout`] | 执行一条命令，返回退出码、stdout、stderr |
| `ssh_list_dir` | `connector_id`, [`path`] | 目录列表：名称、路径、类型、大小、时间 |
| `ssh_read_file` | `connector_id`, `path` | 读取文本文件（UTF-8，最大 256 KB） |
| `ssh_write_file` | `connector_id`, `path`, `content`, [`create_dirs`] | 覆盖文件（最大 1 MB） |
| `ssh_upload_file` | `connector_id`, `local_path`, `remote_path` | 传输本地文件（最大 50 MB） |
| `ssh_test_connection` | `connector_id` | 测试连接 |

## 限制

| 参数 | 值 |
| --- | --- |
| 命令超时 | 最长 300 秒 |
| stdout/stderr 大小 | 各最长 100 KB |
| 文件读取 | 最长 256 KB |
| 文件写入 | 最长 1 MB |
| 文件传输 | 最长 50 MB |

`ssh_exec` 执行**一条**命令并返回状态、stdout 和 stderr。

## 安全

- 凭据用安装的密钥加密。
- 命令需要通过危险命令确认关卡：破坏性操作和网络操作需要授权。
- 连接记忆保存关于服务器和限额的笔记，但**不含密钥**。

## 实践

- 覆盖之前先读取文件：`ssh_read_file` → 修改 → `ssh_write_file`。
- 对于大文件使用 `ssh_upload_file`：它会按 sha256 校验传输。
- 为耗时命令指定超时，以免步骤卡住。

## 相关章节

- [连接器](connectors.md)
- [安全](../operations/security.md)
- [沙箱](../operations/sandbox.md)
