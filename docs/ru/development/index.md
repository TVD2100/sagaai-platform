---
type: Reference
language: ru
title: Разработка
description: Архитектура SagaAI, структура кода, тесты, непрерывная интеграция и выпуск версии.
tags: [development, architecture, testing]
---

# Разработка

[Русский](index.md) · [English](../../en/development/index.md) · [中文](../../cn/development/index.md)

Раздел для тех, кто меняет саму платформу: как устроен код, какие границы
нельзя нарушать и как проверить, что изменение корректно.

## Страницы

- [Архитектура](architecture.md) - слои, направление зависимостей, ключевые решения.
- [Структура кода](code-layout.md) - что в каком пакете лежит.
- [Тесты](testing.md) - уровни, изоляция, как запускать.
- [Непрерывная интеграция](ci.md) - что проверяет `ci_check.py` и CI.
- [Выпуск версии](release.md) - манифест, подпись, публикация.
- [Соглашения о документации](readme-guidelines.md) - как писать README и docs.

## Три правила

1. **Направление зависимостей.** `server/` → `core.gateway` → `core.orchestration`
   → `dev_agent`. Обратных импортов нет.
2. **`core.gateway` не зависит от транспортов.** Ни Streamlit, ни FastAPI, ни
   pydantic.
3. **Каждый файл пакета версионируется.** Правка файла поднимает его версию в
   манифесте.

## Быстрый старт разработчика

```bash
pip install -e ".[api,documents,selenium,ssh,dev]"
python3 scripts/ci_check.py
```

`ci_check.py` прогоняет все ворота качества одним процессом - тот же скрипт
вызывается в CI.

## Связанные разделы

- [Установка](../getting-started/installation.md)
- [Раскладка данных](../operations/data-layout.md)
