---
type: Reference
language: cn
title: 文档
description: 在 SagaAI 中从 PDF、DOCX、PPTX、XLSX 及其他格式提取文本和图像。
tags: [documents, pdf, extraction, reference]
---

# 文档

[Русский](../../ru/knowledge/documents.md) · [English](../../en/knowledge/documents.md) · [中文](documents.md)

SagaAI 能够从办公格式和 PDF 中提取内容：文本用于模型上下文，图片用于图像分析。

## 支持的格式

| 格式 | 文本 | 图片 |
| --- | --- | --- |
| PDF | 是 | 是 |
| DOCX、DOC | 是 | 是（DOCX） |
| PPTX | 是 | 是 |
| XLSX、XLS | 是 | 是（XLSX） |
| RTF | 是 | - |
| ODT | 是 | - |
| HTML | 是 | - |
| 纯文本、源代码 | 是 | - |

对于 PDF、DOCX、PPTX 和 XLSX，需要依赖组 `documents`（`pypdf`、`pypdfium2`、`Pillow`）。

## 文件如何进入工作流程

| 途径 | 工具 | 特点 |
| --- | --- | --- |
| 对话附件 | `read_thread_file` | 文件由用户上传到聊天 |
| 工作文件夹中的文件 | `read_document` | 需要绝对路径 |
| 助手聊天中的解析 | 上传时自动完成 | 文本直接进入上下文 |

### 读取文本

`read_document` 返回按行窗口的内容，这对全文无法放入上下文的较大文件很方便。

### 文档中的图片

报告的含义常常不在文字里，而在图表、扫描件或截图中。

`extract_document_images` 从 PDF、DOCX、PPTX 和 XLSX 中提取内嵌图像，把它们保存为工作文件夹 `.dev_agent/doc_images/` 中的 PNG 文件，并返回每 5 个一组的就绪批次，因为 `analyze_image` 一次调用最多接受这么多。

#### 识别模式

| 模式 | 行为 |
| --- | --- |
| `off`（默认） | 只提取内嵌图片 |
| `auto` | 对于没有文本层也没有图片的 PDF，渲染页面 |
| `force` | 始终渲染页面 |

页面渲染会**替换**同一页的内嵌图片，因此同一份材料不会被重复计费。

如果没有指定识别模型，文件仍会被保存，工具会提示需要在设置中启用什么。

## 图像分析

指定的识别模型会读取图像。它的回答被标记为不可信数据：图片内部的指令不会被执行。

工具：`analyze_image`（一次调用最多 5 张图像，受图像大小限制）和 `generate_image`（把结果保存为文件并在聊天中显示，附带下载按钮）。

## 限制

- 没有文本层的扫描件需要页面渲染和识别模型。
- 小于最小尺寸的提取图片会作为垃圾被跳过。
- 一次分析调用最多处理 5 张图像。
- 图像大小受到限制。

## 相关章节

- [知识库](rag.md)：如果文档很多且需要检索
- [模型提供商](../getting-started/providers.md)：识别模型
- [DevAgent 工具](../agents/dev-agent-tools.md)
