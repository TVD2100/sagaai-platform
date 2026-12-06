---
type: Reference
language: cn
title: 配置
description: SagaAI 的所有环境变量和设置键 - 用途、默认值、优先级。
tags: [configuration, environment, reference]
---

# 配置

[Русский](../../ru/operations/configuration.md) · [English](../../en/operations/configuration.md) · [中文](configuration.md)

平台有两层配置：**数据库中的设置表**和**环境变量**。表单中的值优先：只有当数据库中对应的字段为空时，才会使用环境变量。

## 环境变量

### 路径与数据

| 变量 | 默认值 | 含义 |
| --- | --- | --- |
| `SAGAAI_DATA_DIR` | 安装根目录 | 所有工作数据的根目录 |
| `SAGAAI_INSTALL_ROOT` | 安装根目录 | 命令行命令使用的安装根目录 |

### 加密

| 变量 | 默认值 | 含义 |
| --- | --- | --- |
| `SAGAAI_ENCRYPTION_KEY` | 未设置 | 文本形式的 Fernet 密钥；**最高优先级** |
| `SAGAAI_KEY_FILE` | `~/.sagaai/encryption_key` | 密钥文件的路径（权限 0600） |

### 访问

| 变量 | 默认值 | 含义 |
| --- | --- | --- |
| `SAGAAI_AUTH_PASSWORD` | 未设置 | 表单为空时使用的界面密码 |

### 网络与 TLS

| 变量 | 默认值 | 含义 |
| --- | --- | --- |
| `SAGAAI_VERIFY_TLS` | `true` | 校验证书；`0/false/no/off` 关闭 |
| `SAGAAI_NETWORK_RETRY_DELAY` | `30` | 网络重试之间的间隔，秒 |
| `SAGAAI_NETWORK_RETRY_ATTEMPTS` | `3` | 连续尝试次数 |
| `REQUESTS_CA_BUNDLE` | 未设置 | 所有 HTTPS 请求所用根 CA 的 PEM 路径 |

### 提供商

| 变量 | 含义 |
| --- | --- |
| `SAGAAI_<SERVICE>_KEY` | 当数据库字段为空时使用的提供商 API 密钥 |
| `SAGAAI_<SERVICE>_KEY2` | 第二个参数（例如 Folder ID） |

`<SERVICE>` 是服务键的大写形式，例如 `SAGAAI_DEEPSEEK_KEY`。

### HTTP API

| 变量 | 默认值 | 含义 |
| --- | --- | --- |
| `SAGAAI_API_ENABLED` | 未设置 | `1` 会即使开关关闭也启动 API |
| `SAGAAI_API_BIND` | 未设置 | `host:port`，覆盖设置 |
| `SAGAAI_API_ALLOW_REMOTE` | 未设置 | `1` 确认非 loopback 绑定 |
| `SAGAAI_API_LOG_LEVEL` | `INFO` | 服务器日志级别 |

### 发布与签名

| 变量 | 含义 |
| --- | --- |
| `SAGAII_SIGNING_KEY` | 用于签名的 Ed25519 私钥（注意双写 `I`） |
| `SAGAII_SIGNATURE_KEYRING` | 受信公钥目录（默认 `keys/`） |

### 其他

| 变量 | 含义 |
| --- | --- |
| `SAGAAI_DISABLE_FOLDER_DIALOG` | 关闭系统原生的文件夹选择对话框 |
| `SAGAAI_SANDBOX_GRANTS` | 嵌套沙箱的内部标记 |
| `XDG_CONFIG_HOME` | 把 `zsh/.zshrc` 加入 shell 配置文件的扫描范围 |

## 从 shell 配置导入

平台会从 `~/.zshrc`、`~/.zprofile`、`~/.bashrc`、`~/.bash_profile`、`~/.profile` 和 `$XDG_CONFIG_HOME/zsh/.zshrc` 读取 `export NAME=value`，只添加那些环境中还没有的名称。

这意味着在 shell 配置中导出的密钥无需任何 `.env` 就能被应用看到。

## 数据库中的设置键

### 访问

| 键 | 默认值 | 含义 |
| --- | --- | --- |
| `auth_enabled` | `false` | 密码的总开关 |
| `auth_password` | `""` | 密码（加密存储） |
| `auth_reask_hours` | `12.0` | 重新请求的间隔 |

### HTTP API

| 键 | 默认值 |
| --- | --- |
| `api_enabled` | `false` |
| `api_tokens` | `[]` |
| `api_bind_host` | `127.0.0.1` |
| `api_bind_port` | `8765` |
| `api_allow_remote` | `false` |

### 市场

| 键 | 默认值 |
| --- | --- |
| `marketplace.enabled` | `true` |
| `marketplace.base_url` | `""` |
| `marketplace.allow_code` | `true` |
| `marketplace.require_signature` | `false` |
| `marketplace.channel` | `main` |
| `marketplace.signature_keyring` | `""` |

### 影响安全的员工设置

这些键位于员工的配置中，而不是全局表中：

| 键 | 默认值 | 含义 |
| --- | --- | --- |
| `env_isolation` | `true` | `false` = 完全访问：使用平台环境，没有操作系统隔离 |
| `chat_sandbox` | `true` | `false` 会强制启用 `off` 配置 |
| `sandbox_profile` | `""` | 配置名称；为空 = 使用策略的默认值 |
| `chat_safety_mode` | `false` | 危险命令的确认关卡 |
| `chat_injection_protection` | `true` | prompt-injection 防护 |

## 设置的优先级

1. 表单中的值（数据库）。
2. 环境变量，如果字段为空。
3. 默认值。

对于加密密钥，顺序不同：`SAGAAI_ENCRYPTION_KEY` 优先于密钥文件。

## 检查

```bash
sagaai doctor --verbose
```

显示数据目录、依赖、数据库状态、写权限、加密密钥和令牌是否存在。

## 相关章节

- [数据布局](data-layout.md)
- [模型提供商](../getting-started/providers.md)
- [安全](security.md)
