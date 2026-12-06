# SagaAI - 面向 AI 员工团队的平台

[Русский](README.md) · [English](README.en.md) · [中文](README.zh.md)

**SagaAI** 是一个运行在您的电脑或服务器上的平台，您可以在其中组建并管理一支
AI 员工团队：使用知识库（RAG）、技能（skills）和连接器（connectors）工作的
聊天助手和智能体编排者（orchestrator）。

平台默认已安装一个开发者智能体，它可以自主或半自主地完成网站开发、交互式应用
和程序的任务；另外还有一个通用智能体，随时准备帮助解决任何问题。

您可以随时创建新的专用智能体和助手--只需请开发者智能体来做即可。

一切都在本地运行：数据、对话历史、知识库和智能体记忆都留在您的机器上。只有对
模型的请求会发送给提供商。

许可证--**PolyForm Noncommercial 1.0.0**：学习、个人项目、教育和科学研究免费；
商业使用需另行签订协议。

- **当前版本：** v3.7.0（见[状态](#状态)）
- **环境要求：** Python 3.12+
- **文档：** [docs/](docs/index.md)

## 功能

| | 提供什么 |
| --- | --- |
| 💬 **助手** | 拥有自己的提示词、模型和上下文文件的聊天助手 |
| 👥 **员工** | 具备工具、指令、技能和知识库的自主智能体。现成的 AI 员工可从市场安装，也可按需创建--请开发者智能体来做即可 |
| 🔧 **开发者智能体** | 内置 DevAgent：计划 → 修改 → 测试 → 报告，带备份和回滚。可按需创建新的智能体和助手、RAG 知识库和技能 |
| 🧠 **子智能体与委派** | 处理复杂任务时，智能体可以启动子智能体（蜂群），也可以调用平台上其他智能体。子智能体可与父智能体对话，结果可选地接受独立验证 |
| 📚 **知识库** | 本地检索：无需密钥的 BM25、向量和混合模式。开发者智能体按指定的资料文件夹创建知识库，然后您将其接入所需智能体 |
| 🧩 **技能** | 无需修改代码即可扩展智能体的指令与脚本包。可从外部库加载和安装技能 |
| 🔗 **连接器** | MCP 服务器、SSH/SFTP、GitHub REST，密钥加密存储 |
| ⏰ **日程** | 按时间自动运行任务，无需人工参与 |
| 🛒 **市场** | 带签名校验和回滚的现成实体目录：智能体、助手、技能、知识库、连接器 |
| 🌐 **HTTP API** | 17 个路由、Bearer 令牌、与外部系统集成 |
| ⌨ **控制台** | `sagaai` 用于服务器、cron、CI 和诊断 |

各子系统的详细说明--见[平台](docs/cn/platform/index.md)章节。

## 安装

### macOS 和 Linux

```bash
git clone https://github.com/TVD2100/sagaai-platform SagaAI
cd SagaAI
pip install -r requirements.lock
streamlit run app.py
```

### Windows：ZIP 压缩包

不需要 Git，也不需要 WSL--有一个代码压缩包和 Python 就够了。

1. 下载压缩包：在仓库页面点击 **Code → Download ZIP**。
2. 解压到路径中不含空格和非 ASCII 字符的文件夹，例如 `C:\SagaAI`--
   这样能减少路径长度带来的麻烦。
3. 从 [python.org 下载页面](https://www.python.org/downloads/windows/)
   安装 Python 3.12 或更新版本，安装时勾选 **Add python.exe to PATH**。
4. 在解压后的文件夹中打开 PowerShell 并安装依赖：

   ```powershell
   cd C:\SagaAI
   python -m pip install --upgrade pip
   python -m pip install -r requirements.lock
   ```

5. 启动界面：

   ```powershell
   python -m streamlit run app.py
   ```

6. 打开 <http://localhost:8501>。

通过 `python -m` 启动可免去单独的 `PATH` 步骤，也绕开了 PowerShell 的执行策略。
Windows 中环境变量的设置方式与 POSIX shell 不同：

```powershell
$env:SAGAAI_DATA_DIR = "D:\sagaai-data"
```

### 启动之后

打开 <http://localhost:8501>，在 **设置 → 提供商** 页面填写提供商 API 密钥，
并创建第一位员工。

> `requirements.lock` 是精确版本的唯一来源。如果 `PATH` 中找不到 `streamlit`，
> 请使用 `python3 -m streamlit run app.py`（Windows 上为
> `python -m streamlit run app.py`）。

完整安装说明，包括 `sagaai` 命令行工具、错误排查和 `sagaai doctor` 检查--
见[安装](docs/cn/getting-started/installation.md)章节。

## 适合谁

| 用户群体 | 场景 |
| --- | --- |
| 🎓 学生和教师 | 学习资料、知识点拆解、基于自己笔记的训练器 |
| 🔬 研究人员 | 文献综述、从 PDF 中提取数据、可复现的实验 |
| 🏛️ 非营利组织 | 申请、文档、报告、内部知识库 |
| 🏡 个人项目 | 用于自己任务、不涉及商业应用的助手团队 |
| 💼 团队和企业 | 基于 AI 员工的工作流程--需另行签订协议 |

免费使用条件--见[许可证](#许可证)章节。

## 三种工作方式

| 传输方式 | 用途 | 如何启动 |
| --- | --- | --- |
| Web 界面 | 日常工作 | `streamlit run app.py` → 端口 8501 |
| HTTP API | 与其他系统集成 | `sagaai serve` → `127.0.0.1:8765` |
| 控制台 | 无浏览器的服务器、cron、CI | `sagaai --help` |

三者都走同一个内核，因此同一个请求在任何传输方式下都会得到相同的回答。

- [HTTP API 参考](docs/cn/api/http-api.md)
- [控制台参考](docs/cn/api/cli.md)

## 安全

- **密钥加密**保存，使用安装密钥；API 令牌仅以 SHA-256 形式存储，且只显示一次。
- **沙箱（sandbox）**限制可执行代码；危险命令需通过确认关卡，部分命令始终被
  阻止。访问级别可配置。
- **数据留在您手中**：数据库、历史记录、记忆和知识库--全部本地保存。

究竟哪些受到保护、哪些没有--请阅读[安全](docs/cn/operations/security.md)章节。
那里也有一份诚实的限制清单。

## 文档

完整指南位于 **[docs/](docs/index.md)** 文件夹。提供三种语言：
[俄语](docs/ru/index.md)、[英语](docs/en/index.md)、[中文](docs/cn/index.md)。
格式为 Open Knowledge Format：一个文件一个主题，每个章节以 `index.md` 开头。

| 章节 | 内容 |
| --- | --- |
| [入门](docs/cn/getting-started/index.md) | 安装、首次启动、第一位员工、提供商 |
| [平台](docs/cn/platform/index.md) | 聊天、助手、员工、日程、市场、统计 |
| [智能体](docs/cn/agents/index.md) | DevAgent、委派、记忆、任务日志 |
| [知识](docs/cn/knowledge/index.md) | 知识库、技能、文档 |
| [集成](docs/cn/integrations/index.md) | MCP、SSH、GitHub |
| [API 与控制台](docs/cn/api/index.md) | HTTP API、认证、错误、CLI |
| [运维](docs/cn/operations/index.md) | 配置、数据、备份、更新、沙箱 |
| [开发](docs/cn/development/index.md) | 架构、测试、CI、版本发布 |

仓库根目录中还有：

- [ARCHITECTURE.md](ARCHITECTURE.md) -- 详细的架构说明。
- [AGENT.md](AGENT.md) -- 开发者智能体的约定与限制。
- [SECURITY.md](SECURITY.md) -- 安全政策与漏洞报告流程。
- [PROJECT_MAP.md](PROJECT_MAP.md) -- 项目文件地图。

## 开发

```bash
pip install -e ".[api,documents,selenium,ssh,dev]"
python3 scripts/ci_check.py
```

`ci_check.py` 在一个进程中运行所有质量关卡--代码检查、类型检查、结构预算、
清单、依赖一致性以及整套测试。CI 中调用的也是同一个脚本。

- [架构](docs/cn/development/architecture.md)
- [测试](docs/cn/development/testing.md)
- [持续集成](docs/cn/development/ci.md)

## 状态

> ✅ **稳定版本（v3.7.0）。** 平台已脱离预发布状态：行为、界面和数据格式已
> 固定，小版本保持向后兼容。破坏性变更只可能出现在主版本中，并在发布说明中
> 描述。

> ⚠️ **技能要求。** 本平台面向能够实时分析自主智能体行为并及时中断不必要操作的
> 开发者。由于大语言模型的特性--包括幻觉和任务误解--智能体可能造成损害。
> 使用本软件即表示您对 AI 智能体的行为承担全部责任。
>
> 软件按「原样」提供，不附带任何担保。[完整许可证文本](LICENSE)。

## 许可证

SagaAI 基于 **[PolyForm Noncommercial 1.0.0](LICENSE)** 许可证分发
（© 2026 Deinekin T.V.）。

**免费许可：** 学习与自我教育、教育（学校、大学--无论经费来源）、科学与公共
研究、不涉及商业应用的个人和业余项目、非营利组织（慈善基金会、政府机构、
医疗、环境保护）。允许在上述目的下使用、修改和分发本平台；转让副本时，接收方
必须获得许可证文本和声明 `Required Notice: Copyright (c) 2026 Deinekin T.V.`

**需另行签订协议：** 商业使用，包括将平台嵌入业务流程、基于平台提供付费服务
以及转售解决方案。
