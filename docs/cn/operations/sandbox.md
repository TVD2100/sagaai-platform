---
type: Reference
language: cn
title: 沙箱与命令确认
description: SagaAI 的隔离配置、各自隔离什么、设置矩阵、确认流程以及运行日志。
tags: [sandbox, security, isolation, reference]
---

# 沙箱与命令确认

[Русский](../../ru/operations/sandbox.md) · [English](../../en/operations/sandbox.md) · [中文](sandbox.md)

两个互相独立的机制：

- **沙箱**决定运行中的代码能够触及什么。
- **确认关卡**决定危险操作前是否询问。

解除其中一个并不会解除另一个。

## 配置

隔离等级：`none` → `process` → `os` → `container` → `remote`。

| 配置 | 层级 | 文件系统 | 网络 | 环境 | 超时 |
| --- | --- | --- | --- | --- | --- |
| `read_only` | os | 只读项目 | 无 | 过滤 | 120 秒 |
| `workspace_write`（默认） | os | 写入项目 + HOME/TMPDIR | 无 | 过滤 | 300 秒 |
| `network` | os | 写入项目 + `/tmp` | 有 | 过滤 | 300 秒 |
| `legacy_process` | process→os | 按用户权限 | 有 | 过滤 | 300 秒 |
| `off` | none | 按用户权限 | 有 | **平台环境** | 300 秒 |

### 每个提供者隔离什么

| 提供者 | 文件系统 | 网络 | PID | 不隔离什么 |
| --- | --- | --- | --- | --- |
| `process` | ❌ | ❌ | 进程组 | 什么都不隔离，只裁剪环境 |
| `seatbelt`（macOS） | ✅ | ✅ | ❌ | 信号、ptrace、exec |
| `bwrap`（Linux） | ✅ | ✅ | ✅ | - |
| `wsl` | 取决于发行版 | 取决于 | - | 如果 bwrap 不可用，Windows 磁盘会完全可见 |
| `container` | ✅ | ✅ | ✅ | 仅挂载的路径 |

### `legacy_process` 的特点

`legacy_process` 配置没有隔离上限，因此策略会选择 ≥ `process` 的**最强可用提供者**。在装有 `seatbelt` 或 `bwrap` 的机器上，它会以 `os` 运行。真正的“无隔离”只有 `off`。

### 隔离配置中的密钥保护

`seatbelt` 和 `bwrap` 禁止读取：`*.db`、`*.pem`、`*.key`、`.env`，目录 `personal/`、`connectors/`、`keys/`、`certs/`、`services/`、`system_prompts/`，以及 `~/.ssh`、`~/.aws`、`~/.gnupg`、`~/.netrc`、`~/.config/gcloud`、`~/Library/Keychains`、`~/.sagaai`。

在 `off` 下这些禁令**不起作用**。

## 设置矩阵

| `env_isolation` | `chat_sandbox` | `sandbox_profile` | 结果 |
| --- | --- | --- | --- |
| `true` | `true` | 空 | `workspace_write` |
| `true` | `true` | `read_only` | `read_only` |
| `true` | `true` | `network` | `network` |
| `true` | `true` | `legacy_process` | `legacy_process`（最强提供者） |
| `true` | `true` | `off` | `off` |
| `true` | `true` | 未知名称 | **拒绝** - 配置名称不会被猜测 |
| `true` | `false` | 任意 | `off` |
| `false` | 任意 | 忽略 | `off` |

如果没有所需层级或所需能力的提供者，启动会**拒绝**，而不是静默地放宽限制。

## 确认关卡

### 分类

三个级别：`safe`、`confirm`、`blocked`。

**Deny floor - 9 条规则**，在任何配置下都会被阻止：

- `rm -rf /`、`rm -rf ~`、`rm -rf $HOME`、`rm -rf /*`
- `rm -rf --no-preserve-root`
- `mkfs*`
- `dd ... of=/dev/sd|nvme|disk|hd|mmcblk`
- `> /dev/sd|nvme|...`
- `curl ... | sh`、`wget ... | sh`
- `shutdown`、`reboot`、`halt`、`poweroff`、`init 0`、`init 6`
- fork 炸弹 `:(){ :|:& };:`
- `find / -delete`、`find / -exec rm`

Floor 在关卡**之前**检查，并且与它无关。按文本匹配，包括注释。

**Confirm - 18 条 shell 规则和 14 条 python 规则**：删除文件、修改权限、安装软件包、管理服务、`sudo`、网络工具、`eval`、`pickle.load`、套接字、`ctypes` 等等。

**Safe - 85 个命令名**：`echo`、`ls`、`cat`、`grep`、`git`、`python`、`pytest`、`ruff`、`node`、`npm`、`make`、`sqlite3`、`mkdir`、`cp`、`mv` 等等。

### 列表形式与字符串

| 形式 | 判定 | 原因 |
| --- | --- | --- |
| `subprocess.run(["pytest", ...])` | Safe | 参数列表，名称在允许列表中 |
| `subprocess.run("pytest ...", shell=True)` | Confirm | 字符串可能带有管道和重定向 |
| `subprocess.run(["rm", ...])` | Confirm | 名称在 deny 列表中 |
| `subprocess.run(["sh","-c","rm -rf /"])` | Blocked | 按字面量触发的 floor |

由 49 个名称组成的列表即使采用列表形式也被禁止：`rm`、`shred`、`dd`、`mkfs`、`chmod`、`chown`、`sudo`、`curl`、`wget`、`nc`、`ssh`、`iptables`、`systemctl`、`reboot`、`apt-get` 等等。

### 确认流程

1. 分析参数和脚本文本。
2. Floor → 无条件拒绝。
3. 关卡关闭 → 启动。
4. 关卡开启 → 检查票据：
   - `allow` → 启动；
   - `deny` → 以 `denied_by_user` 拒绝；
   - 没有票据 → **挂起**：运行进入等待状态，界面出现 Allow / Deny 按钮。

票据的生命周期：默认 TTL **300 秒**（最大 3600），绑定到操作的指纹。指纹不匹配会删除票据。

### Headless 与子智能体

子智能体身边没有人。需要确认的操作**不会把它挂起**：它会收到 `confirmation_required` 拒绝，然后要么在不需确认的情况下改写操作，要么报告阻塞点。

Deny floor 在 headless 中与其它地方一样会被检查。

## 运行日志

表 `sandbox_runs` 记录**每一次**被调度的启动，包括拒绝。

| 字段 | 内容 |
| --- | --- |
| `tool`, `profile`, `isolation`, `provider` | 启动了什么以及如何启动 |
| `request_fingerprint` | 对工具、argv、cwd、环境变量名、代码取的 sha256 |
| `thread_id`, `workspace` | 在哪里 |
| `limits_json` | 应用的限额 |
| `denied`, `ok`, `returncode`, `timed_out`, `cancelled`, `error` | 结果 |
| `log_path` | 日志文件的路径 |
| `stdout_tail`, `stderr_tail` | 最后 4000 个字符，**不经遮蔽** |

保留期限：30 天，但不超过最新的 5000 行。

**日志无法还原实际执行了什么**：argv 和代码不会保存在其中，只有指纹。

## 资源限制

| 限制 | 默认值 |
| --- | --- |
| 超时 | 300 秒 |
| 内存 | 2048 MB |
| CPU | 300 秒 |
| 进程 | 64 |
| 输出 | 64 000 字节 |
| 文件 | 256 MiB |

限额相对于配置只能**下调**：工具不能请求更多。

## 相关章节

- [安全](security.md)
- [配置](configuration.md)
- [员工](../platform/orchestrators.md)
- [委派](../agents/delegation.md)
