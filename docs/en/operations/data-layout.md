---
type: Reference
language: en
title: Data layout
description: What SagaAI stores on disk - DATA_DIR, the databases, history, knowledge bases, memory, service directories.
tags: [data, storage, paths, reference]
---

# Data layout

[Русский](../../ru/operations/data-layout.md) · [English](data-layout.md) · [中文](../../cn/operations/data-layout.md)

## `DATA_DIR`

`DATA_DIR` is the root of all working data.

| Condition | Value |
| --- | --- |
| `SAGAAI_DATA_DIR` is set | Its value |
| Not set | **The installation root** - the directory containing the `core/` package |

> **By default the data lies inside the repository copy.** For an experiment that
> is convenient; for a production installation it is not. Set `SAGAAI_DATA_DIR`
> before the first launch.

## Databases

Two **separate** databases, not one:

| File | What it contains |
| --- | --- |
| `sagaai.db` | Assistants, assistant dialogs, configuration, instructions, schedules, marketplace, the sandbox journal |
| `devagent.db` | Only employee dialogs |

The split allows writing employee conversations without blocking reads of the
rest.

## Directory structure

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

## Separately from `DATA_DIR`

| Path | What |
| --- | --- |
| `<installation root>/apps/` | New projects; contains `AGENT.md` |
| `<installation root>/.dev_agent/updates/` | Downloaded updates and backups |
| `<installation root>/.dev_agent/running.json` | The "platform is running" marker |
| `<installation root>/.dev_agent/orchestration/` | Long-lived run records |
| `<working folder>/.dev_agent/backups/` | Backups of project files |
| `~/.sagaai/encryption_key` | The encryption key (0600) |

`apps/` is deliberately tied to the installation rather than to `DATA_DIR`: a
project must stay in place if the data folder was moved.

## The employee tree

```
<DATA_DIR>/orchestrators/<slug>/
├── orchestrator.json      # конфигурация
├── system_prompt.md       # промпт
├── instructions/<id>.md   # инструкции
└── functions/<name>.py    # собственные функции
```

## The assistant tree

```
<DATA_DIR>/assistants/<slug>/
├── manifest.json
├── prompt.md
└── files/
```

## The knowledge base tree

```
<DATA_DIR>/rag_bases/<slug>/
├── manifest.json
├── files/
└── index.db
```

## The connection tree

```
<DATA_DIR>/connectors/<id>/
├── manifest.json    # секреты зашифрованы
└── memory.md
```

## Personal memory

```
<DATA_DIR>/personal/
├── user.md                      # карточка владельца
├── orchestrators/<slug>.md      # заметки сотрудника
├── projects/<hash>.md           # заметки о проекте
└── .backups/                    # предыдущие версии
```

## What is excluded from git

The databases, the history, the memory, the connections, the caches and the keys
are listed in `.gitignore`. That is why notes and dialogs get neither into the
project repository nor into an entity export.

## Moving the installation

To move everything to another machine:

1. Copy `DATA_DIR` in full.
2. Copy the encryption key file (or set the same `SAGAAI_ENCRYPTION_KEY`).
3. Copy `apps/` if there are projects there.

Without the key the saved secrets cannot be decrypted.

## Cleanup

| What may be deleted | What will be lost |
| --- | --- |
| `.marketplace/cache/` | The catalog cache; it will reload |
| `.dev_agent/updates/pending/` | Updates downloaded but not applied |
| Old folders in `history/` | The corresponding dialogs |
| `<working folder>/.dev_agent/tool_results/` | Dumps of large results |

**Do not delete** `personal/`, `agents_data/`, `connectors/` - they hold data that
cannot be restored.

## Related sections

- [Configuration](configuration.md)
- [Backup and restore](backup-restore.md)
- [Agent memory](../agents/memory.md)
