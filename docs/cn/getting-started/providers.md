---
type: How-to
language: cn
title: 模型提供商
description: 如何配置 API 密钥、选择主模型、图像识别与生成模型，以及网页搜索。
tags: [providers, models, api-keys, configuration]
---

# 模型提供商

[Русский](../../ru/getting-started/providers.md) · [English](../../en/getting-started/providers.md) · [中文](providers.md)

SagaAI 不包含自己的模型：它调用外部 API。运行所需的一切就是至少一个提供商的访问密钥。

## 支持的提供商

| 提供商 | API 类型 |
| --- | --- |
| Yandex AI Studio | OpenAI 兼容 |
| DeepSeek | OpenAI 兼容，另有一个用于网页搜索的 Anthropic 兼容 endpoint |
| Cloud.ru Foundation Models | OpenAI 兼容（包括 GigaChat） |

提供商定义位于 `defaults/services/*.json`。模型列表是这些数据的一部分，而不是代码的一部分，因此它可以在不发布平台新版本的情况下更新。

## 在哪里设置密钥

### 方式 1. “提供商”页面（推荐）

**设置 → 提供商**。每个提供商都有密钥字段和辅助参数字段（例如 Yandex 的 Folder ID）。值使用安装密钥加密后保存在数据库中。

### 方式 2. 环境变量

```bash
export SAGAAI_DEEPSEEK_KEY="sk-…"
export SAGAAI_YANDEXAI_KEY="…"
export SAGAAI_YANDEXAI_KEY2="…"   # второй параметр, например Folder ID
```

名称按 `SAGAAI_<SERVICE>_KEY` 组成。只有在数据库中的相应字段为空时才使用该变量：表单中的值始终优先。

平台还会从 shell 配置文件（`~/.zshrc`、`~/.bashrc`、`~/.profile` 等）中读取 `export NAME=value`，并把其中缺失的名称加入进程环境。

## 哪些模型在哪里选择

| 模型 | 在哪里指定 | 做什么 |
| --- | --- | --- |
| 主模型 | 员工的“模型”标签页 | 智能体循环的所有步骤 |
| 图像识别 | 同一处 | `analyze_image` 工具 |
| 图像生成 | 同一处 | `generate_image` 工具 |
| 页面加载 | 同一处 | `url_fetch` 工具 |
| 网页搜索 | 员工设置 | `web_search` 工具 |

### “可供编排器使用的模型”列表

主模型和网页搜索模型的选择**只**显示该列表中的模型。其中包含已确认能与工具协同工作的模型，否则智能体循环可能无法结束。

该列表在“提供商”页面通过每个提供商的多选框编辑，并可用“恢复内置列表”按钮重置。

图像识别、图像生成模型以及页面加载模型**不做过滤**：它们执行单次请求，而不是工具循环。

### 如果模型从列表中消失会怎样

已保存的模型会保留在设置中并带有警告。它不会被静默替换：您必须知道自己在使用未确认列表之外的模型。

## 网页搜索

网页搜索由员工聊天面板中的开关启用。它使用单独的搜索模型，其选择同样受“编排器可用模型”列表的限制。

搜索深度由 `search_context_size` 参数指定：`low`、`medium` 或 `high`。

## 页面加载

如果指定了页面加载模型，或者勾选了“使用 Selenium”复选框，则为员工开放 `url_fetch` 工具。

- **页面加载模型**通过提供商的 Search/Fetch API 工作。
- **Selenium** 在 headless 浏览器中打开页面；其可见文本由主模型转换为 Markdown。需要 `selenium` 包和浏览器驱动；缺少它们时工具会返回安装提示。

启用 Selenium 期间，页面加载模型的选择器会被隐藏：转换由主模型完成。

该工具会校验 URL：只允许 `http`/`https`，地址中不能带登录名和密码，禁止私有地址和本地地址。内容会被净化，标记为不可信数据，并限制在 30 000 个字符以内。

## 加密密钥

所有机密（API 密钥、密码、连接器令牌）都使用 Fernet 密钥加密。

| 项目 | 位置 |
| --- | --- |
| 默认密钥 | `~/.sagaai/encryption_key`（权限 0600） |
| 自定义密钥文件路径 | `SAGAAI_KEY_FILE` |
| 直接放在变量中的密钥 | `SAGAAI_ENCRYPTION_KEY`（优先级最高） |

> **请保存好密钥。** 没有它，已保存的机密无法解密。把安装迁移到另一台机器时，请将密钥与数据库一起迁移。

## 检查

1. 设置密钥。
2. 打开任意员工，进入“模型”标签页，选择模型。
3. 发送一个简短任务。
4. 如果收到提供商错误，请检查密钥以及提供商侧的限额。

`SAGAAI_VERIFY_TLS=false` 会关闭 TLS 证书校验。不推荐这样做：没有校验时密钥可能被拦截。对于企业代理，请使用 `REQUESTS_CA_BUNDLE` 指定您 CA 的 PEM 文件。

## 相关章节

- [配置](../operations/configuration.md)：所有环境变量。
- [员工](../platform/orchestrators.md)：在哪里指定模型。
- [故障排查](../operations/troubleshooting.md)：提供商错误。
