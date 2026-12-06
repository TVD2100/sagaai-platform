---
type: How-to
language: cn
title: 故障排查
description: SagaAI 诊断 - 症状、原因、处理；在哪里查看日志以及如何检查安装。
tags: [troubleshooting, diagnostics, how-to]
---

# 故障排查

[Русский](../../ru/operations/troubleshooting.md) · [English](../../en/operations/troubleshooting.md) · [中文](troubleshooting.md)

## 第一步总是同一个

```bash
sagaai doctor --verbose
```

该命令不会改变任何东西，并检查：解释器、数据目录、依赖、两个数据库和 schema 修订版本、写权限、加密密钥、API 令牌、调度器。

## 启动与安装

| 症状 | 原因 | 处理 |
| --- | --- | --- |
| `streamlit: command not found` | 包不在 PATH 中 | `python3 -m streamlit run app.py` |
| `ModuleNotFoundError: core` | 不是从副本根目录启动 | 切换到根目录后重试 |
| 没有内置员工 | 安装不是在 `-e` 模式下进行的 | `pip install -e .` |
| `Could not find a version that satisfies…` | pip 缓存损坏 | `pip install --no-cache-dir -r requirements.lock` |
| 端口 8501 被占用 | 另一个进程 | `streamlit run app.py --server.port 8600` |
| 首次启动很慢 | 创建目录和迁移 | 这是正常的，只会发生一次 |

## 提供商与模型

| 症状 | 原因 | 处理 |
| --- | --- | --- |
| 模型列表为空 | 未设置提供商密钥 | [提供商](../getting-started/providers.md) |
| `api_key_missing` | 密钥未保存 | 检查“提供商”页面 |
| `provider_http_error` 401/403 | 密钥错误或已过期 | 重新签发密钥 |
| `provider_http_error` 429 | 提供商的限额 | 等待或更换模型 |
| `network_error` | DNS、连接被拒、网关 | 检查网络和代理 |
| `provider_truncated` | 预算花在推理上 | 降低 `reasoning_effort` |
| 模型从列表中消失 | 不在“可供编排器使用”中 | 检查“提供商”页面上的列表 |
| 员工无法完成任务 | 模型处理工具的能力较差 | 从已确认的列表中选择模型 |

## 员工与任务

| 症状 | 原因 | 处理 |
| --- | --- | --- |
| “未选择文件夹” | 新对话开始时没有文件夹 | 用“选择文件夹”区块选择文件夹 |
| 任务因超时而中断 | 时间预算 | 增加 `deadline_seconds` 或简化任务 |
| 步数用尽 | 步数限额 | 增加 `max_steps` 或拆分任务 |
| 子智能体不响应 | 完成之前没有结果 | 等待或检查状态 |
| “等待回答：N” | 子智能体提出了问题 | 通过父级回答 |
| 任务无法启动 | 对话中还有另一个运行 | 等待或取消 |

## 知识库

| 症状 | 原因 | 处理 |
| --- | --- | --- |
| 搜索什么也找不到 | 知识库未建立索引 | 启动索引 |
| 向量搜索为空 | 没有嵌入或密钥 | 启用 `bm25` 或配置 YandexAI |
| 西里尔字母 slug 被拒绝 | 需要拉丁字母或数字 | 手动指定 slug |
| 索引正在重建 | schema 版本发生变化 | 这只会发生一次 |

## 计划任务

| 症状 | 原因 | 处理 |
| --- | --- | --- |
| 计划任务不触发 | 平台已关闭 | 调度器运行在进程内部 |
| heartbeat 过期 | 进程没有 tick | 检查界面是否打开 |
| 规则处于暂停状态 | 连续三次失败 | 查看原因并恢复 |
| 历史中有空缺 | 平台当时被关闭 | 这是 `missed`，而不是故障 |

## HTTP API

| 症状 | 原因 | 处理 |
| --- | --- | --- |
| 503 `api_disabled` | API 已关闭 | 在“访问权限”页面启用 |
| 503 `api_not_configured` | 没有有效令牌 | 创建令牌 |
| 401 `invalid_token` | 令牌已撤销或错误 | 创建新的 |
| 409 `run_in_progress` | 对话中已有运行 | 等待完成 |
| 429 `too_many_runs` | 超过 2 个根运行 | 等待 |
| 503 `db_not_ready` | schema 未迁移 | 启动平台一次 |
| 服务器无法启动，代码 3 | 另一个进程持有锁 | 停止第二个实例 |
| 400 `host_not_allowed` | `Host` 请求头不在列表中 | 用正确的地址访问 |

详见：[API 错误](../api/errors.md)。

## 安全与沙箱

| 症状 | 原因 | 处理 |
| --- | --- | --- |
| `blocked_operation` | Deny floor | 该命令在任何配置下都被禁止 |
| 子智能体出现 `confirmation_required` | 关卡已启用，但身边没有人 | 在不需确认的情况下改写操作 |
| `denied_by_user` | 您按下了 Deny | 换一种方法重试 |
| 隔离配置不可用 | 没有所需层级的提供者 | 安装 `bubblewrap`/Docker 或更换配置 |
| 密钥进入了日志 | 日志不会被遮蔽 | 手动清理 `sandbox_runs` |

详见：[沙箱](sandbox.md)。

## 更新

| 症状 | 原因 | 处理 |
| --- | --- | --- |
| “没有更新” | 版本相同 | 确实没有更新 |
| 签名错误 | 密钥或签名不匹配 | 检查 `keys/` 和渠道 |
| `apply` 拒绝 | 平台正在运行 | 停止它 |
| 更新被部分应用 | 替换过程中出错 | 回滚会自动执行 |

## 在哪里查看日志

| 内容 | 位置 |
| --- | --- |
| HTTP API 日志 | 进程的 stderr；使用 systemd 时 - journald |
| 沙箱日志 | `<DATA_DIR>/logs/sandbox/*.log` |
| 沙箱运行日志 | 表 `sandbox_runs` |
| 对话转录 | `<DATA_DIR>/history/<thread_id>/transcript.jsonl` |
| 任务日志 | `<DATA_DIR>/history/<thread_id>/task_states/` |
| 更新历史 | `.dev_agent/updates/state.json` |

## 何时直接查数据库

直接查询数据库是诊断工具，而不是工作方式：

```bash
sqlite3 "$SAGAAI_DATA_DIR/sagaai.db" "SELECT name FROM sqlite_master WHERE type='table';"
```

在查询不熟悉的表之前，请先查看 schema：

```bash
sqlite3 "$SAGAAI_DATA_DIR/sagaai.db" "PRAGMA table_info(schedules);"
```

## 相关章节

- [配置](configuration.md)
- [数据布局](data-layout.md)
- [备份与恢复](backup-restore.md)
- [API 错误](../api/errors.md)
