---
type: Reference
language: cn
title: 知识
description: 知识库（RAG）、技能库以及文档内容提取。
tags: [knowledge, rag, skills]
---

# 知识

[Русский](../../ru/knowledge/index.md) · [English](../../en/knowledge/index.md) · [中文](index.md)

本章介绍如何让智能体访问您的材料，并在不修改平台代码的情况下扩展它们的能力。

## 页面

- [知识库（RAG）](rag.md)：为文档建立索引并检索它们。
- [技能库](skills.md)：面向智能体的指令与脚本包。
- [文档](documents.md)：读取 PDF、DOCX、PPTX、XLSX 和图片。

## 该选什么

| 任务 | 工具 |
| --- | --- |
| 按规章和手册回答 | [知识库](rag.md) |
| 需要按相关性检索的大型文档集 | [知识库](rag.md) |
| 始终需要整篇使用的小规模文件集 | 助手文件或 `file_context` |
| 可重复的工作方法（如何做 X） | [技能](skills.md) |
| 一次性解析某个 PDF 或 DOCX | [文档](documents.md) |
| 报告中的图表和扫描件 | [文档](documents.md) + 图像分析 |

## 相关章节

- [员工](../platform/orchestrators.md)：在哪里指定知识库和技能。
- [市场](../platform/marketplace.md)：现成的知识库和技能。
