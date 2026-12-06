---
type: Reference
language: cn
title: 智能体
description: DevAgent、向子智能体委派、三个记忆存储以及任务日志。
tags: [agents, devagent, delegation]
---

# 智能体

[Русский](../../ru/agents/index.md) · [English](../../en/agents/index.md) · [中文](index.md)

本节介绍内置的开发者智能体（agent）DevAgent，以及让自主工作保持可控的机制：委派、记忆和任务日志。

## 页面

- [DevAgent](dev-agent.md) - 它是什么、如何工作、审批模式。
- [DevAgent 工作流程](dev-agent-workflow.md) - 从任务到经过验证的结果：计划、修改、测试、报告。
- [DevAgent 工具](dev-agent-tools.md) - 工具参考。
- [委派](delegation.md) - 子智能体、限额、后台运行、向父级提问。
- [记忆](memory.md) - 三个互相独立的存储以及为什么需要三个。
- [任务日志](task-journal.md) - 多步任务的外部记忆。

## 核心思想

没有边界的自主智能体是风险，而不是能力。因此 DevAgent 围绕三个约束机制构建：

1. **审批。** 计划在修改之前展示；自主模式需要显式开启。
2. **可回滚。** 每个文件在修改前都会备份；提供快照和完整回滚。
3. **验证。** 在代码检查（linter）和测试通过之前，修改不算完成；报告中会列出实际验证的内容。

## 相关章节

- [员工](../platform/orchestrators.md) - 编排器（orchestrator）的通用模型。
- [沙箱](../operations/sandbox.md) - 可执行代码如何被限制。
- [安全](../operations/security.md) - 完整的威胁模型。
