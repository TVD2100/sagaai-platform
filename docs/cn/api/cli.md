---
type: Reference
language: cn
title: sagaai 控制台
description: SagaAI 命令行工具参考 - 所有命令、标志、返回码和 JSON 输出格式。
tags: [cli, console, reference]
---

# 控制台 `sagaai`

[Русский](../../ru/api/cli.md) · [English](../../en/api/cli.md) · [中文](cli.md)

控制台是进入平台的第三个平等入口：用于没有浏览器的服务器、cron 任务、CI 和初始配置。

## 启动方式

| 形式 | 何时可用 |
| --- | --- |
| `sagaai` | 执行 `pip install -e .` 之后 |
| `python3 -m sagaai` | 始终可用，在副本根目录执行 |
| `./bin/sagaai` | 始终可用；启动器自己把根目录加入 `sys.path` |

三种方式都调用同一个函数 - 行为完全一致。

**控制台不导入 Streamlit 和 HTTP 栈**：在没有它们的服务器上，除启动界面本身之外的所有命令都能正常工作。

## 全局标志

| 标志 | 作用 |
| --- | --- |
| `--json` | 在 stdout 上输出恰好一个 JSON 对象 |
| `--version`, `-V` | 平台版本，以代码 0 退出 |
| `--help` | 命令帮助 |

`--version` 在**解析命令树之前**就被处理，因此某个命令模块损坏也不会隐藏版本号。

不带命令启动会打印帮助并返回 **2**。

## 命令

### `sagaai doctor`

诊断安装情况，**不做任何改动**。

```bash
sagaai doctor --verbose
```

检查：解释器版本、数据目录、依赖、两个数据库和 schema 修订版本、写权限、加密密钥、API 令牌、调度器。

任何 ERROR 级别的检查都会导致返回代码 **1**；警告不算失败。

### `sagaai run`

把任务交给员工并等待结果。

```bash
sagaai run --agent dev_agent --task "Проверь README" --json
```

| 标志 | 含义 |
| --- | --- |
| `--agent SLUG` | **必填** |
| `--task TEXT` | **必填** |
| `--workspace PATH` | 工作文件夹 |
| `--max-steps N` | 步数限额 |
| `--timeout SECONDS` | 等待时间，默认 3600 |

返回码的特殊之处：

| 情形 | 代码 |
| --- | --- |
| 运行成功完成 | 0 |
| 运行失败或被取消 | 1 |
| **暂停**（计划、问题、确认） | **0** - 这是结果，不是错误 |
| 等待超时 | **3**，此时工作**不会**被取消 |

### `sagaai serve`

启动 HTTP API。

```bash
sagaai serve --host 0.0.0.0 --port 8765 --allow-remote
```

| 标志 | 含义 |
| --- | --- |
| `--host` | 绑定的主机 |
| `--port` | 端口 |
| `--allow-remote` | 确认非 loopback 绑定 |

该命令执行冷启动，并把控制权交给服务器的唯一实现。

### `sagaai ui`

启动 Web 界面。

```bash
sagaai ui --port 8600 --headless
```

| 标志 | 含义 |
| --- | --- |
| `--port` | 端口，默认 8501 |
| `--headless` | 不打开浏览器 |
| `--` 之后 | 传递给 Streamlit 的参数 |

Streamlit 以**子进程**方式启动，不会被导入。

### `sagaai token`

管理 Bearer 令牌。

```bash
sagaai token create --scope dev_agent --note "n8n" --expires 2026-12-31
sagaai token list
sagaai token revoke 3f9a1c02
```

| 子命令 | 参数 |
| --- | --- |
| `create` | `--scope SLUG`（可重复，默认 `*`）、`--note TEXT`、`--expires YYYY-MM-DD` |
| `list` | - |
| `revoke` | `ID`（公开的 8 字符 id） |

令牌**只打印一次**：只存储 SHA-256。

### `sagaai update`

更新流水线。

```bash
sagaai update check
sagaai update stage --only core/x.py
sagaai update apply --yes
sagaai update rollback core/x.py
```

| 子命令 | 参数 |
| --- | --- |
| `check` | `--channel URL\|dir` |
| `stage` | `--channel`, `--only PATH…` |
| `apply` | `--yes`, `--force` |
| `rollback` | `PATH`（可选）, `--yes`, `--force` |

平台运行期间，`apply` 会以代码 **3** 拒绝。文件替换会带备份进行。

### `sagaai backup`

数据库快照。

```bash
sagaai backup create --label "перед миграцией"
sagaai backup list
sagaai backup restore 20261206T0030
```

| 子命令 | 参数 |
| --- | --- |
| `create` | `--label TEXT` |
| `list` | - |
| `restore` | `ID`, `--yes`, `--force` |

快照由 SQLite 引擎完成，并做完整性检查。恢复会在替换之前创建一个保险快照。

### `sagaai migrate`

数据库迁移。

```bash
sagaai migrate --yes
```

| 标志 | 含义 |
| --- | --- |
| `--yes` | 确认 |
| `--no-backup` | 迁移前不做快照 |

顺序：快照 → schema 迁移 → 完整性检查。迁移失败时会自动回滚。

### `sagaai agents`

员工及其 slug 的列表。

```bash
sagaai agents --all
```

| 标志 | 含义 |
| --- | --- |
| `--all` | 增加描述、工具、`auto_apply` |

## 返回码

| 代码 | 名称 | 含义 |
| --- | --- | --- |
| **0** | OK | 操作已执行 |
| **1** | FAILURE | 尝试过但未成功 |
| **2** | CONFIG | 请求或安装未配置为执行该操作 |
| **3** | CONFLICT | 资源被其他进程或活动运行占用 |

同一个代码块会被加到每个命令的 `--help` 末尾，这样就没有任何命令会以不同方式描述它们。

### 与 HTTP 状态码的对应关系

| HTTP | 代码 |
| --- | --- |
| 400, 401, 403, 404, 409, 413, 422, 501 | 2 |
| 429, 503 | 3 |
| 500 | 1 |

## `--json` 格式

成功：

```json
{"ok": true, "command": "agents", "exit_code": 0, "version": "3.6.1", "data": {...}}
```

错误：

```json
{"ok": false, "command": "run", "exit_code": 1, "version": "3.6.1",
 "error": {"code": "run_failed", "message": "...", "hint": "..."}}
```

进度输出到 **stderr**，因此用脚本解析结果很方便。

## 确认

破坏性命令（`update apply`、`update rollback`、`migrate`、`backup restore`）需要确认：

| 情形 | 行为 |
| --- | --- |
| 终端 | 在 stderr 中询问 `[y/N]` |
| 无 TTY 的脚本 | 拒绝，代码 **2**，提示 `re-run with --yes` |
| 回答“否” | 代码 **2**，`cancelled_by_user` |
| `Ctrl-C` / EOF | 代码 **2**，取消 |

接受 `y`、`yes`、`д`、`да`，不区分大小写。

## 特点

- 命令从不调用 `sys.exit`，也从不打印堆栈。
- `SAGAAI_INSTALL_ROOT` 覆盖安装根目录（供 `update`、`backup restore`、`migrate`、`serve`、`ui` 使用）。
- 状态标记是 ASCII 的：`[ ok ] [warn] [fail] [ -- ]`。

## 相关章节

- [HTTP API](http-api.md)
- [认证](authentication.md)
- [更新](../operations/updates.md)
- [备份与恢复](../operations/backup-restore.md)
