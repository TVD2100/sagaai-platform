---
type: Reference
language: ru
title: Инструменты DevAgent
description: Справочник по инструментам агента - чтение, правка, поиск, выполнение кода, делегирование, память, документы.
tags: [devagent, tools, reference]
---

# Инструменты DevAgent

[Русский](dev-agent-tools.md) · [English](../../en/agents/dev-agent-tools.md) · [中文](../../cn/agents/dev-agent-tools.md)

Справочник по инструментам, которые агент видит в системном промпте. Вызовы
оформляются fenced JSON-блоками:

```json
{"tool": "read_file", "args": {"path": "README.md"}}
```

Несколько независимых вызовов можно объединять в один батч.

## Файлы и код

| Инструмент | Аргументы | Что делает |
| --- | --- | --- |
| `read_file` | `path`, [`offset`], [`limit`] | Читает файл целиком или окном |
| `list_files` | [`subdir`], [`max_depth`] | Листинг каталога |
| `propose_file` | `path`, `content` | Полная запись файла |
| `apply_patch` | `path`, `edits` | Точечные замены по якорям |
| `verify_file` | `path`, [`expected_substrings`] | Читает файл обратно и проверяет содержимое |
| `search_in_files` | `query`, [`regex`], [`subdir`], [`extensions`] | Поиск по тексту проекта |
| `scan_folder` | - | Обзор рабочей папки целиком |
| `assess_workspace` | - | Классификация проекта |
| `build_project_map` | - | Структурная карта проекта |
| `write_project_map` | `responsibilities` | Запись `PROJECT_MAP.md` |
| `write_doc` | `doc`, `content` | Запись управляемого документа |
| `read_doc` | `doc`, [`offset`], [`limit`] | Чтение управляемого документа |

### Выбор инструмента правки

| Ситуация | Инструмент |
| --- | --- |
| Новый файл или файл ≤ 100 строк | `propose_file` с полным содержимым |
| Точечная правка в файле > 100 строк | `apply_patch` с точными якорями |
| 3+ правок в большом файле | Несколько последовательных `apply_patch` |
| Полная перезапись большого файла | `propose_file` после полного чтения |
| Добавление в конец файла | `apply_patch` с якорем `<END>` |

## Бэкапы и откат

| Инструмент | Аргументы | Что делает |
| --- | --- | --- |
| `create_backup` | `path`, [`note`] | Снимок одного файла |
| `restore_backup` | `path`, [`version`] | Восстановление файла из бэкапа |
| `show_history` | `path` | История бэкапов файла |
| `snapshot_all` | [`note`] | Снимок всего проекта |
| `list_snapshots` | - | Список снимков |
| `restore_all` | `snapshot_id` | Полный откат проекта |

## Выполнение

| Инструмент | Аргументы | Что делает |
| --- | --- | --- |
| `run_test` | `code` или `path` | Запуск теста в изоляции |
| `run_code` | `code` или `path` | Запуск произвольного кода |

Оба работают в песочнице. Профиль изоляции определяется настройками
сотрудника; опасные команды проходят через гейт подтверждения.

## Рабочая папка

| Инструмент | Аргументы | Что делает |
| --- | --- | --- |
| `current_workspace` | - | Текущая папка, режим одного файла |
| `set_workspace` | `path` | Выбор рабочей папки |
| `set_target_file` | `file_path` | Режим одного файла |
| `current_install` | - | Корень установки и папка `apps/` |
| `list_recent_workspaces` | - | Недавние папки |

## Делегирование

| Инструмент | Аргументы | Что делает |
| --- | --- | --- |
| `spawn_agent` | `agent_slug`, `request`, [`background`] | Запуск субагента |
| `subagent_status` | `run_id` / `root_run_id` | Состояние запуска |
| `subagent_result` | `run_id`, [`wait_seconds`] | Результат завершённого запуска |
| `read_subagent_state` | `run_id`, [`section`] | Журнал субагента |
| `read_subagent_thread` | `run_id`, [`mode`] | Переписка субагента |
| `resume_subagent` | `run_id`, [`request`] | Продолжение запуска |
| `cancel_subagent` | `run_id`, [`cascade`] | Остановка запуска |
| `sleep` | `seconds`, [`until`] | Ожидание события |
| `ask_parent` | `question`, [`options`] | Вопрос родителю из субагента |
| `answer_child` | `run_id`, `answer` | Ответ субагенту |
| `verify_result` | `run_id`, `criteria` | Проверка результата верификатором |
| `invoke_assistant` | помощник + запрос | Один вызов помощника |

## Память

| Инструмент | Аргументы | Что делает |
| --- | --- | --- |
| `get_personal_memory` | [`scope`] | Чтение личной памяти |
| `set_personal_memory` | `content`, [`scope`], [`mode`] | Запись личной памяти |
| `list_personal_memory` | - | Список областей памяти |
| `memory_status` | - | Объявленные уровни рабочей памяти |
| `memory_read` | `level` | Чтение уровня |
| `memory_append` | `level`, `row`/`text` | Добавление записи |
| `memory_search` | `level`, `query` | Поиск по уровню |
| `memory_rotate` | `level` | Архивирование старой части |

## Журнал задач

| Инструмент | Аргументы | Что делает |
| --- | --- | --- |
| `task_state_init` | `task`, [`plan`], [`architecture`] | Открыть журнал задачи |
| `task_state_read` | [`compact`] | Прочитать журнал |
| `task_state_update` | `section`, `content` | Обновить раздел |
| `task_state_mark_step` | `step_id`, [`status`], [`verification`] | Отметить шаг |
| `task_state_clear` | - | Архивировать задачу |

## Знания

| Инструмент | Аргументы | Что делает |
| --- | --- | --- |
| `rag_search` | `slug`, `query`, [`top_k`] | Поиск по базе знаний |
| `rag_get_chunks` | `slug`, `chunk_ids` / `source`+`chunk_indices` | Добор соседних фрагментов |
| `list_rag_bases` | - | Список доступных баз |
| `list_skills_library` | - | Список навыков |
| `get_skill_folder` | `skill_id` | Папка навыка |
| `get_skill_prompt` | `skill_id` | Инструкции навыка |
| `get_skill_file` | `skill_id`, `filename` | Файл навыка |

## Документы

| Инструмент | Аргументы | Что делает |
| --- | --- | --- |
| `read_document` | `path` (абсолютный) | Извлечение текста из PDF/DOCX/PPTX/XLSX |
| `read_thread_file` | `file_name`, [`offset`], [`limit`] | Чтение вложения диалога |
| `list_thread_files` | - | Список вложений диалога |
| `extract_document_images` | `path`/`file_name`, [`ocr`] | Извлечение картинок из документа |
| `analyze_image` | `images`, [`prompt`] | Анализ изображений |
| `generate_image` | `prompt`, [`output_path`] | Генерация изображения |

## Веб

| Инструмент | Аргументы | Что делает |
| --- | --- | --- |
| `web_search` | `query`, [`allowed_domains`], [`instructions`] | Поиск в интернете |
| `url_fetch` | страница + инструкции | Загрузка страницы как Markdown |

## Диалоги

| Инструмент | Аргументы | Что делает |
| --- | --- | --- |
| `get_history_index` | [`start`], [`limit`] | Индекс истории |
| `get_history_messages` | `indices` | Сообщения по индексам |
| `search_in_threads` | `query`, [`thread_id`], [`scope`] | Поиск по диалогам |
| `list_threads` | [`limit`], [`offset`] | Список диалогов |
| `read_thread` | [`thread_id`], [`offset`] | Чтение диалога |

## Коннекторы

| Инструмент | Что делает |
| --- | --- |
| `ghr_*` | GitHub REST: репозитории, файлы, коммиты, теги |
| `ssh_*` | SSH/SFTP: команды, файлы, каталоги |
| `mcp_*` | MCP-серверы: список инструментов, вызов инструмента |

## Связанные разделы

- [DevAgent](dev-agent.md)
- [Делегирование](delegation.md)
- [Память](memory.md)
- [Песочница](../operations/sandbox.md)
