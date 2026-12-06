---
type: Reference
language: cn
title: 数据布局
description: SagaAI 在磁盘上保存什么 - DATA_DIR、数据库、历史、知识库、记忆、服务目录。
tags: [data, storage, paths, reference]
---

# 数据布局

[Русский](../../ru/operations/data-layout.md) · [English](../../en/operations/data-layout.md) · [中文](data-layout.md)

## `DATA_DIR`

`DATA_DIR` 是所有工作数据的根目录。

| 条件 | 值 |
| --- | --- |
| 设置了 `SAGAAI_DATA_DIR` | 它的值 |
| 未设置 | **安装根目录** - 包含 `core/` 包的目录 |

> **默认情况下数据位于仓库副本内部。** 用于试验时这很方便，但用于生产安装则不合适。请在第一次启动之前设置 `SAGAAI_DATA_DIR`。

## 数据库

两个**独立的**数据库，而不是一个：

| 文件 | 包含什么 |
| --- | --- |
| `sagaai.db` | 助手、助手的对话、配置、指令、计划任务、市场、沙箱日志 |
| `devagent.db` | 仅员工的对话 |

这种划分让员工的往来消息可以被写入，而不阻塞其余内容的读取。

## 目录结构

```
<DATA_DIR>/
├── sagaai.db                    # основная база
├── devagent.db                  # диалоги сотрудников
├── history/                     # по папке на диалог
│   └── <thread_id>/
│       ├── files/               # вложения диалога
│       ├── transcript.jsonl     # транскрипт
│       ├── subagents/           # транскрипты субагентов
│       └── task_states/         # журналы задач
├── orchestrators/<slug>/        # сотрудники: источник истины
├── assistants/<slug>/           # помощники: источник истины
├── rag_bases/<slug>/            # базы знаний
├── skills/                      # библиотека навыков + skills.json
├── connectors/<id>/             # подключения + память
├── personal/                    # личная память
├── agents_data/<slug>/          # рабочая память ролей
├── system_prompts/              # пользовательские промпты
└── .marketplace/                # кэш, реестр, журнал прогонов
```

## 位于 `DATA_DIR` 之外

| 路径 | 内容 |
| --- | --- |
| `<安装根目录>/apps/` | 新项目；包含 `AGENT.md` |
| `<安装根目录>/.dev_agent/updates/` | 已下载的更新和备份 |
| `<安装根目录>/.dev_agent/running.json` | “平台正在运行”标记 |
| `<安装根目录>/.dev_agent/orchestration/` | 运行的长期记录 |
| `<工作文件夹>/.dev_agent/backups/` | 项目文件的备份 |
| `~/.sagaai/encryption_key` | 加密密钥（0600） |

`apps/` 被有意绑定到安装目录，而不是 `DATA_DIR`：即使数据文件夹被移走，项目也应该留在原处。

## 员工目录树

```
<DATA_DIR>/orchestrators/<slug>/
├── orchestrator.json      # конфигурация
├── system_prompt.md       # промпт
├── instructions/<id>.md   # инструкции
└── functions/<name>.py    # собственные функции
```

## 助手目录树

```
<DATA_DIR>/assistants/<slug>/
├── manifest.json
├── prompt.md
└── files/
```

## 知识库目录树

```
<DATA_DIR>/rag_bases/<slug>/
├── manifest.json
├── files/
└── index.db
```

## 连接目录树

```
<DATA_DIR>/connectors/<id>/
├── manifest.json    # секреты зашифрованы
└── memory.md
```

## 个人记忆

```
<DATA_DIR>/personal/
├── user.md                      # карточка владельца
├── orchestrators/<slug>.md      # заметки сотрудника
├── projects/<hash>.md           # заметки о проекте
└── .backups/                    # предыдущие версии
```

## 什么被排除在 git 之外

数据库、历史、记忆、连接、缓存和密钥都列在 `.gitignore` 中。因此笔记和对话既不会进入项目仓库，也不会进入实体的导出。

## 迁移安装

要把所有内容迁移到另一台机器：

1. 完整复制 `DATA_DIR`。
2. 复制加密密钥文件（或设置相同的 `SAGAAI_ENCRYPTION_KEY`）。
3. 如果 `apps/` 中有项目，请复制它。

没有密钥，已保存的密钥（secret）将无法解密。

## 清理

| 可以删除什么 | 会丢失什么 |
| --- | --- |
| `.marketplace/cache/` | 目录缓存；会重新加载 |
| `.dev_agent/updates/pending/` | 已下载但未应用的更新 |
| `history/` 中的旧文件夹 | 对应的对话 |
| `<工作文件夹>/.dev_agent/tool_results/` | 大型结果的导出文件 |

**不要删除** `personal/`、`agents_data/`、`connectors/` - 那里的数据无法恢复。

## 相关章节

- [配置](configuration.md)
- [备份与恢复](backup-restore.md)
- [智能体记忆](../agents/memory.md)
