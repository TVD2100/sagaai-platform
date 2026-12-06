---
type: Reference
language: cn
title: 入门
description: SagaAI 的安装、首次启动、第一个员工以及模型提供商（provider）配置。
tags: [getting-started, installation]
---

# 入门

[Русский](../../ru/getting-started/index.md) · [English](../../en/getting-started/index.md) · [中文](index.md)

本章带您从一台空机器走到一个能响应任务的可用员工。请按顺序阅读。

## 页面

- [安装](installation.md)：环境要求、安装依赖、启动界面、安装命令行工具、验证可用性。
- [首次启动](first-run.md)：启动时发生了什么、新用户会看到什么，以及需要经过哪些步骤。
- [第一个员工](first-employee.md)：创建编排器、选择模型、第一个任务。
- [模型提供商](providers.md)：API 密钥、模型选择、图像识别与生成模型、网页搜索。

## 最短路径

如果您已经熟悉 Python 项目，整个过程只需四条命令：

```bash
git clone https://github.com/TVD2100/sagaai-platform SagaAI
cd SagaAI
pip install -r requirements.lock
streamlit run app.py
```

然后打开 <http://localhost:8501>，在“设置”页面填写提供商的 API 密钥，
并创建第一个员工。

## 需要准备什么

- Python 3.12 或更高版本。
- 至少一个受支持模型提供商的 API 密钥。
- 为界面准备一个空闲端口 8501（如果计划使用 HTTP API，还需要 8765）。

## 后续步骤

首次启动之后，请转到[平台](../platform/index.md)一节，
了解您需要哪些子系统。
