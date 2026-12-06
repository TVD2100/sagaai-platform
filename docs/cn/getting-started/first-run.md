---
type: Tutorial
language: cn
title: 首次启动
description: SagaAI 冷启动时会发生什么、新用户会看到什么，以及到第一次可用的对话之前需要经过哪些步骤。
tags: [tutorial, first-run, onboarding]
---

# 首次启动

[Русский](../../ru/getting-started/first-run.md) · [English](../../en/getting-started/first-run.md) · [中文](first-run.md)

这是一次分步的入门引导。请按顺序完成各步骤，结束时您将得到一个能响应任务的可用员工。

## 第 1 步. 启动界面

从副本根目录执行：

```bash
streamlit run app.py
```

打开 <http://localhost:8501>。

## 第 2 步. 了解启动时发生了什么

平台执行了冷启动。以下是它按顺序做的事情：

1. 应用了此前已下载的延迟更新。
2. 恢复了中断的市场安装。
3. 对两个数据库应用了模式迁移。
4. 如果数据目录不存在则创建它们。
5. 启动了计划任务调度器。
6. 打开了界面。

随后平台检查了依赖。如果缺少某些组件，您会看到带有 `pip install …` 提示的警告。

## 第 3 步. 配置模型提供商

没有 API 密钥，任何助手都不会响应。请打开：

**设置 → 提供商**（在侧边栏中，**设置**区块）。

每个提供商都有密钥字段。配置一个就够了，例如 DeepSeek。值以加密形式保存在数据库中。

不使用界面的替代方式是环境变量：

```bash
export SAGAAI_DEEPSEEK_KEY="sk-…"
```

变量名由 `SAGAAI_<SERVICE>_KEY` 组成，其中 `<SERVICE>` 是大写的服务标识。表单中的值优先于环境变量。

详见：[模型提供商](providers.md)。

## 第 4 步. 打开“关于”页面

首次启动时会打开 **🏠 关于** 页面。上面有四张“从哪里开始”卡片，每张都指向相应的页面：

| 卡片 | 指向 |
| --- | --- |
| ⚙️ LLM 配置 | “设置”页面 |
| 🔧 DevAgent 配置 | 内置员工的设置 |
| 🧩 助手 | 助手管理器 |
| 👥 员工 | 员工列表 |

下方是所选界面语言下的完整用户指南。

## 第 5 步. 创建第一个员工

选择 **👥 员工** 卡片，将打开列表。点击创建按钮，填写名称和角色，选择模型。内置的 **Employee Creator** 能根据自然语言描述组装员工。

详见：[第一个员工](first-employee.md)。

## 第 6 步. 下达第一个任务

在侧边栏中打开该员工，在输入框中输入任务并发送。员工按步骤工作：每个步骤都在消息流中可见，工具调用可以展开。

## 接下来做什么

| 我想要 | 去哪里 |
| --- | --- |
| 了解助手与员工的区别 | [助手](../platform/assistants.md)、[员工](../platform/orchestrators.md) |
| 让智能体访问自己的文档 | [知识库](../knowledge/rag.md) |
| 处理代码 | [DevAgent](../agents/dev-agent.md) |
| 按计划运行任务 | [计划任务](../platform/schedules.md) |
| 限制对界面的访问 | [安全](../operations/security.md) |
| 把平台嵌入自己的系统 | [HTTP API](../api/http-api.md) |

## 首次启动的常见问题

**员工列表为空。** 安装不是以 `-e` 模式完成的，或者 `defaults/` 目录不可访问。请重新安装：`pip install -e .`。

**员工返回提供商错误。** API 密钥未设置或不正确。请在“提供商”页面检查；详情见[故障排查](../operations/troubleshooting.md)一节。

**界面要求输入密码。** 有人在“访问”页面启用了密码保护。可以通过 `SAGAAI_AUTH_PASSWORD` 变量重置密码，或者在数据库中关闭开关。

## 相关章节

- [安装](installation.md)
- [模型提供商](providers.md)
- [界面与导航](../platform/interface.md)
