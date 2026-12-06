---
type: How-to
language: cn
title: 安装 SagaAI
description: 如何在 macOS、Linux 和 Windows 上安装依赖、启动 Web 界面并安装 sagaai 命令行工具。
tags: [installation, setup, python]
---

# 安装 SagaAI

[Русский](../../ru/getting-started/installation.md) · [English](../../en/getting-started/installation.md) · [中文](installation.md)

SagaAI 是一个普通的 Python 应用。安装由三个相互独立的步骤组成，每一步都可以单独完成：

1. 安装依赖；
2. 启动 Web 界面；
3. （可选）安装包以获取 `sagaai` 命令。

## 要求

| 组件 | 要求 |
| --- | --- |
| Python | **3.12 或更高版本**（`pyproject.toml`，`requires-python = ">=3.12"`） |
| 操作系统 | macOS、Linux、Windows |
| 磁盘 | 依赖和数据库约占 300 MB |
| 网络 | 访问模型提供商的 API 时需要 |

检查解释器版本：

```bash
python3 --version
```

如果版本低于 3.12，请安装较新的 Python 并创建虚拟环境，平台无法在 3.11 及更低版本上运行。

## 第 1 步. 获取代码

```bash
git clone https://github.com/TVD2100/sagaai-platform SagaAI
cd SagaAI
```

没有 Git 时：在仓库页面上选择 **Code → Download ZIP**，解压归档文件并进入生成的文件夹。

## 第 2 步. 安装依赖

```bash
pip install -r requirements.lock
```

`requirements.lock` 是**精确版本的唯一来源**：其中以哈希固定了所有包。`requirements.txt` 和 `requirements-api.txt` 只包含可接受的版本范围，用作重新生成 lock 文件的输入；它们不用于安装。

如果从 lock 安装失败并提示 `Could not find a version that satisfies the
requirement`，而该版本在 PyPI 上确实存在，原因通常是 pip 缓存损坏。请禁用缓存重新安装：

```bash
pip install --no-cache-dir -r requirements.lock
```

### 可选依赖组

基础依赖集覆盖界面、存储和模型调用。其余部分按组安装：

| 组 | 添加的内容 |
| --- | --- |
| `api` | FastAPI、uvicorn、httpx，即 HTTP API |
| `documents` | pypdf、pypdfium2、Pillow，即 PDF 与图片解析 |
| `selenium` | 通过 headless 浏览器加载网页 |
| `ssh` | paramiko，即 SSH/SFTP 连接器 |
| `dev` | pytest，即测试 |

完整的开发依赖集：

```bash
pip install -e ".[api,documents,selenium,ssh,dev]"
```

## 第 3 步. 启动界面

```bash
streamlit run app.py
```

打开 <http://localhost:8501>。如果找不到 `streamlit` 命令，请通过模块启动：

```bash
python3 -m streamlit run app.py
```

端口可以修改：`streamlit run app.py --server.port 8600`。

> **首次启动会比平常更久。** 平台会创建数据目录、应用数据库模式迁移并检查依赖。这只发生一次。

## 第 4 步. 安装 `sagaai` 命令（可选）

步骤 1 到 3 从副本启动平台，但不会安装命令行工具。完整安装是同一套流程再加上包本身：

```bash
pip install -e .
sagaai --version   # печатает версию платформы, например 3.6.1
```

> **仅限 editable 安装。** 平台根据副本根目录推算数据目录（`defaults/`、`langs/`、`services/`、数据库）。`-e` 模式保留这种对应关系；从 wheel 的常规安装会丢失它，平台将在没有内置员工和本地化文件的情况下启动。

即使不安装包，命令仍可通过两种方式使用：

```bash
python3 -m sagaai --help
./bin/sagaai --help      # лаунчер сам добавляет корень копии в sys.path
```

## 第 5 步. 验证安装

```bash
sagaai doctor --verbose
```

`doctor` 不会做任何修改：它检查解释器版本、数据目录、依赖、两个数据库和模式版本、写入权限、加密密钥、API 令牌以及调度器。任何错误（ERROR）都会返回码 1，而警告（WARNING）不算失败。

## Windows

不需要 WSL。顺序相同：安装 Python 3.12，在 PowerShell 中执行 `pip install -r requirements.lock` 和 `streamlit run app.py`。

环境变量的设置方式与 POSIX shell 不同：

```powershell
$env:SAGAAI_DATA_DIR = "D:\sagaai-data"
```

## 平台把数据写到哪里

默认情况下，所有工作数据（数据库、对话历史、知识库、连接器、员工记忆）都**位于副本根目录**。这便于实验，但不适合生产安装。要把它们放到单独的位置，请在首次启动前设置 `SAGAAI_DATA_DIR`：

```bash
export SAGAAI_DATA_DIR=/var/lib/sagaai
streamlit run app.py
```

详细的目录布局见[数据布局](../operations/data-layout.md)一节。

## 如果某些功能不工作

| 现象 | 需要检查什么 |
| --- | --- |
| `streamlit: command not found` | `python3 -m streamlit run app.py` |
| `ModuleNotFoundError: core` | 从副本根目录启动，而不是从子目录 |
| 端口 8501 被占用 | `streamlit run app.py --server.port 8600` |
| 提供商列表为空 | 未设置 API 密钥：[模型提供商](providers.md) |
| 平台启动后没有员工 | 安装不是 `-e` 模式：请重新安装 `pip install -e .` |

完整的诊断场景列表见[故障排查](../operations/troubleshooting.md)一节。

## 下一步

- [首次启动](first-run.md)
- [模型提供商](providers.md)
- [配置](../operations/configuration.md)
