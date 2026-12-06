---
type: Reference
language: cn
title: GitHub
description: 在 SagaAI 中通过 REST 操作 GitHub - 仓库、文件、提交、标签、批量发布。
tags: [github, git, integrations, reference]
---

# GitHub

[Русский](../../ru/integrations/github.md) · [English](../../en/integrations/github.md) · [中文](github.md)

**GitHub** 连接让智能体通过 REST API 访问仓库：读写文件、创建提交和标签、用一次提交发布一批文件。

## 要求

一个普通的 **Personal Access Token**（classic 或 fine-grained），并拥有对目标仓库的权限。

> 如果 GitHub 的 MCP 服务器对 classic 令牌返回 403，请使用细粒度的 `github_pat_*`。这是特定服务器的限制，而不是平台的限制。

## 创建连接

**设置 → 连接器 → 通用服务 → GitHub**。填写名称和令牌，然后测试连接。

## 工具

### 仓库

| 工具 | 作用 |
| --- | --- |
| `ghr_list_repos` | 账号的仓库列表 |
| `ghr_create_repo` | 创建仓库 |
| `ghr_get_repo_info` | 仓库的元数据 |
| `ghr_test_connection` | 测试连接 |

### 文件

| 工具 | 作用 |
| --- | --- |
| `ghr_read_file` | 读取文件 |
| `ghr_read_file_meta` | 文件的元数据（`sha`、大小），不含内容 |
| `ghr_upload_file` | 创建**新**文件 |
| `ghr_update_file` | 更新已有文件 |
| `ghr_delete_file` | 删除文件 |
| `ghr_list_files` | 目录顶层的列表 |
| `ghr_get_tree` | 仓库的目录树（递归或非递归） |

### 批量发布

| 工具 | 何时使用 |
| --- | --- |
| `ghr_batch_commit` | 在同一个提交中发布多个带内容的文件 |
| `ghr_batch_commit_paths` | 在同一个提交中发布磁盘上的多个本地文件 |
| `ghr_batch_upsert` | 批量创建/更新，并跳过未变更的文件 |

对于大文件，`ghr_batch_commit_paths` 更合适：内容不需要嵌入调用中。

### 提交与引用

| 工具 | 作用 |
| --- | --- |
| `ghr_get_commit` | 按 SHA 获取提交对象 |
| `ghr_get_ref` | 分支头 |
| `ghr_create_ref` | 创建分支或标签 |
| `ghr_create_tag` | 标签：轻量标签或附注标签 |

## 修改文件的正确顺序

1. `ghr_read_file` - 取得内容和**当前的 `sha`**。
2. 进行修改。
3. 用这个 `sha` 调用 `ghr_update_file`。

没有当前的 `sha`，更新会被拒绝：GitHub 以此防止覆盖他人的修改。

## 发布多个文件

最好使用一次批量提交。顺序：

1. 用 `ghr_batch_commit_paths`（或 `ghr_batch_commit`）带上提交消息。
2. 事后校验：`ghr_get_tree` 并核对每个文件的 blob-SHA。
3. 出现差异意味着文件没有推送上去，或者推送的是旧版本 - 那就用一个单独的提交重新发布，并重复核对。

## 安全

GitHub 的写入工具（`ghr_upload_file`、`ghr_update_file`、`ghr_delete_file`、`ghr_batch_commit`、`ghr_batch_commit_paths`、`ghr_batch_upsert`、`ghr_create_repo`）会被标记为危险，但**不会被阻止** - 它们本身不包含破坏性命令。在启用确认关卡时，这些调用需要授权。

## 限制

- `.github/workflows/*` 文件无法通过 API 发布 - GitHub 禁止这样做。
- 单个文件有大小限制；对于大文件请使用从磁盘的批量发布。
- 令牌只对它被授予的那些仓库有权限。

## 相关章节

- [连接器](connectors.md)
- [安全](../operations/security.md)
- [沙箱](../operations/sandbox.md)
