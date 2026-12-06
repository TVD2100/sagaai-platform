---
type: Reference
language: en
title: Knowledge
description: Knowledge bases (RAG), the skills library and document content extraction.
tags: [knowledge, rag, skills]
---

# Knowledge

[Русский](../../ru/knowledge/index.md) · [English](index.md) · [中文](../../cn/knowledge/index.md)

This section is about how to give agents access to your materials and extend their
capabilities without changing platform code.

## Pages

- [Knowledge bases (RAG)](rag.md) - indexing documents and searching through them.
- [Skills library](skills.md) - packages of instructions and scripts for agents.
- [Documents](documents.md) - reading PDF, DOCX, PPTX, XLSX and images.

## What to choose

| Task | Tool |
| --- | --- |
| Answers according to policies and reference books | [Knowledge bases](rag.md) |
| A large document corpus with relevance search | [Knowledge bases](rag.md) |
| A small set of files always needed in full | Assistant files or `file_context` |
| A repeatable working method (how to do X) | A [skill](skills.md) |
| A one-off analysis of a single PDF or DOCX | [Documents](documents.md) |
| Diagrams and scans inside a report | [Documents](documents.md) + image analysis |

## Related sections

- [Employees](../platform/orchestrators.md) - where bases and skills are assigned.
- [Marketplace](../platform/marketplace.md) - ready-made bases and skills.
