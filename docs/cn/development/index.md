---
type: Reference
language: cn
title: 开发
description: SagaAI 的架构、代码结构、测试、持续集成与版本发布。
tags: [development, architecture, testing]
---

# 开发

[Русский](../../ru/development/index.md) · [English](../../en/development/index.md) · [中文](index.md)

本节面向修改平台本身的人：代码是如何组织的、哪些边界不可违反，以及如何验证改动是正确的。

## 页面

- [架构](architecture.md) - 分层、依赖方向、关键决策。
- [代码结构](code-layout.md) - 哪个包里有什么。
- [测试](testing.md) - 层级、隔离、如何运行。
- [持续集成](ci.md) - `ci_check.py` 和 CI 检查什么。
- [版本发布](release.md) - 清单、签名、发布。
- [文档约定](readme-guidelines.md) - 如何编写 README 和 docs。

## 三条规则

1. **依赖方向。** `server/` → `core.gateway` → `core.orchestration` → `dev_agent`。没有反向导入。
2. **`core.gateway` 不依赖传输层。** 既没有 Streamlit，也没有 FastAPI 和 pydantic。
3. **每个包文件都带版本。** 修改文件会提升它在清单中的版本。

## 开发者快速开始

```bash
pip install -e ".[api,documents,selenium,ssh,dev]"
python3 scripts/ci_check.py
```

`ci_check.py` 用一个进程跑完所有质量关卡 - CI 调用的也是同一个脚本。

## 相关章节

- [安装](../getting-started/installation.md)
- [数据布局](../operations/data-layout.md)
