---
type: Reference
language: cn
title: 平台
description: SagaAI 的面向用户的子系统：聊天、助手、员工、计划任务、市场、统计、界面。
tags: [platform, ui, overview]
---

# 平台

[Русский](../../ru/platform/index.md) · [English](../../en/platform/index.md) · [中文](index.md)

本章介绍用户每天都会接触到的东西。每个页面都回答两个问题：这是什么，以及如何使用它。

## 基本概念

SagaAI 中有两类 AI 实体，理解它们的区别是第一件要做的事：

| | 助手（`assistant`） | 员工（`orchestrator`） |
| --- | --- | --- |
| 做什么 | 回复消息 | 按步骤执行任务 |
| 工具 | 没有 | 有，而且可以配置 |
| 智能体循环 | 单次请求 | 多个步骤直到出结果 |
| 文件 | 自己的附件 | 项目工作文件夹 |
| 委派 | 没有 | 可以启动其他智能体 |
| 适用于 | 文本、翻译、文档解析 | 多步骤的工作任务 |

两类实体都在界面中创建、编辑和删除，都会进入统一的“历史”，都会消耗在“统计”中可见的令牌。

## 页面

- [界面与导航](interface.md)：侧边栏结构、主题、语言、界面热点。
- [聊天](chat.md)：与助手协作：发送、文件、上下文、令牌。
- [助手](assistants.md)：创建和配置聊天配置。
- [员工](orchestrators.md)：创建和配置自主智能体。
- [计划任务](schedules.md)：无需人工参与、按时间运行任务。
- [市场](marketplace.md)：现成实体的目录。
- [统计](statistics.md)：按时期和模型统计令牌消耗。
- [对话历史](history.md)：所有对话的统一列表。

## 不在本章范围内

| 主题 | 位置 |
| --- | --- |
| DevAgent 与子智能体 | [智能体](../agents/index.md) |
| 知识库与技能 | [知识](../knowledge/index.md) |
| 连接器 | [集成](../integrations/index.md) |
| 设置、安全、沙箱 | [运维](../operations/index.md) |
