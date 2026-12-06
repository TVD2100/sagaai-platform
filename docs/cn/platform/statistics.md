---
type: Reference
language: cn
title: 统计
description: SagaAI 按时期、提供商和模型统计的令牌消耗。
tags: [statistics, tokens, monitoring, reference]
---

# 统计

[Русский](../../ru/platform/statistics.md) · [English](../../en/platform/statistics.md) · [中文](statistics.md)

**设置 → 统计** 页面基于助手和员工的真实对话显示令牌消耗。

## 统计什么

| 维度 | 显示什么 |
| --- | --- |
| 时期 | 日、周、月、任意区间 |
| 提供商 | 每个服务的消耗 |
| 模型 | 每个模型的消耗 |

数据取自两个数据库：`sagaai.db`（助手）和 `devagent.db`（员工），因此图景是完整的。

## 不统计什么

理解边界比数字本身更重要：

- 在收到回答之前就以错误结束的请求不产生消耗：提供商不对其计费，平台也看不到它们。
- 缓存令牌单独显示为一个份额：它们更便宜，但并非免费。
- 图像识别和生成的消耗与文本请求分开统计。
- 对话之外的提供商调用（例如为 RAG 做向量化）不计入对话总量。

## 如何解读数字

聊天中的令牌行显示分布：输入令牌、缓存占比、输出令牌。缓存会降低成本，但会占用上下文空间。

回答很短而输入令牌占比很高，说明系统提示词很大或历史很长。经济模式以及清理历史会有帮助。

## 相关章节

- [聊天](chat.md)：对话中的令牌行
- [员工](orchestrators.md)：经济模式与限制
- [模型提供商](../getting-started/providers.md)
