---
type: Reference
language: cn
title: 技能库
description: SagaAI 中的技能是什么、它与助手的区别、磁盘上的结构以及如何启用。
tags: [skills, agents, reference]
---

# 技能库

[Русский](../../ru/knowledge/skills.md) · [English](../../en/knowledge/skills.md) · [中文](skills.md)

**技能**是一个包含指令（有时还有脚本）的文件包，用于扩展智能体的能力。技能不是数据库中的配置：它是库中的一个文件夹，注册在注册表中。

## 技能与助手是不同的东西

这是最常见的混淆点，因此我们明确区分。

| | 技能（`skill`） | 助手（`assistant`） |
| --- | --- | --- |
| 是什么 | 包含指令的文件包 | 数据库中的配置 |
| 存放在哪里 | `DATA_DIR/skills/<folder>/` | `DATA_DIR/assistants/<slug>/` |
| 由谁使用 | 调用该技能的智能体 | 用户通过聊天使用 |
| 如何接入 | 在员工设置中启用 | 在侧边栏中选择 |
| 是否可以包含代码 | 是，辅助脚本 | 只有上下文文件 |
| 模型 | 没有自己的模型，使用智能体的模型 | 有自己的模型和温度 |

技能不会被自动调用：智能体**手动**通过工具加载它的指令。

## 磁盘上的布局

```
<DATA_DIR>/skills/
├── skills.json              # реестр
└── <folder>/
    ├── SKILL.md             # или AGENT_SYSTEM_PROMPT.md
    └── <файлы навыка>
```

`skills.json` 中的记录：

```json
{"id": "...", "name": "...", "description": "...", "folder": "..."}
```

该子系统只允许编辑**元数据**（名称、描述、文件夹名）。它从不修改技能的文件本身。

## 如何启用技能

在员工的设置中，打开“技能”标签页并勾选所需项。已启用的技能会对智能体的工具可用。

## 智能体如何使用技能

1. `list_skills_library()`：已安装技能的列表及其标识符。
2. `get_skill_folder(skill_id)`：路径和文件列表。
3. `get_skill_prompt(skill_id)`：把技能指令加载到上下文。
4. `get_skill_file(skill_id, filename)`：读取单个文件。

技能文件夹位于项目工作文件夹**之外**，因此普通的文件读取无法到达那里，只有这些工具可以。

## 安装方式

| 方式 | 接受什么 |
| --- | --- |
| ZIP 归档 | 单个技能，或带技能子文件夹的仓库 |
| 本地文件夹 | 直接指定技能文件夹 |
| GitHub URL | `github.com/owner/repo`、子文件夹链接或分支归档 |
| 市场 | 目录中的现成技能 |

### 安装安全

- ZIP 解压受到 path traversal 防护。
- 从 GitHub 下载被限制为单个仓库或子文件夹。
- 大小受到限制。

## 按描述创建技能

DevAgent 能够按自然语言请求创建技能，也能改编来自其他 AI 智能体生态的技能。该流程在内置指令 Skill Developer 中说明。

## 内置技能 Rag Base Creator

在首次启动时安装，无需目录即可使用。它从 markdown 文档构建知识库：带上下文标头的分块、写入清单和索引。正是它设定了那些与内核默认值不同的默认值（1800 个字符，overlap 0）。

## 在哪里查看

**设置 → 技能库**：列表、安装、编辑元数据、删除。

## 相关章节

- [知识库](rag.md)
- [员工](../platform/orchestrators.md)
- [市场](../platform/marketplace.md)
- [DevAgent 工具](../agents/dev-agent-tools.md)
