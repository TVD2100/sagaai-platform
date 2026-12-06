---
type: How-to
language: cn
title: 测试
description: SagaAI 测试集如何组织、有哪些层级、如何运行，以及回归失败时该怎么做。
tags: [testing, pytest, how-to]
---

# 测试

[Русский](../../ru/development/testing.md) · [English](../../en/development/testing.md) · [中文](testing.md)

## 运行

```bash
# весь набор
python3 -m pytest

# один файл
python3 -m pytest tests/test_apply_patch.py

# одна функция
python3 -m pytest tests/test_apply_patch.py::test_exact_anchor
```

所有测试都**从副本根目录**运行：导入路径和配置必须与发布时一致。

## 测试集的组织

| 文件夹 | 包含什么 |
| --- | --- |
| `tests/` | 单元测试和集成测试 |
| `tests/scenarios/` | 按用户路径的场景测试 |
| `tests/conftest.py` | 公共 fixture |
| `tests/_test_isolation.py` | 防止状态泄漏 |

文件名描述了领域：`test_agent_loop_*`、`test_marketplace_*`、`test_rag_*`、`test_sandbox_*` 等等。

## 验证层级

| 层级 | 检查内容 |
| --- | --- |
| 单元 | 单个函数或类 |
| 集成 | 模块之间的交互 |
| 契约 | 公开 JSON 的形状（golden） |
| 场景 | 完整的用户路径 |
| 导入 | 依赖方向以及不存在被禁止的导入 |

## 隔离

**如果完整测试集失败而单个测试通过 - 第一假设是隔离问题，而不是回归。**

典型原因：

- `sys.modules` 中有泄漏的条目（`core.*`、`storage.*`、`ui.*`）；
- 被缓存的数据库引擎；
- 文件之间没有撤销的 monkeypatch；
- 共享的临时目录。

请检查 `sys.modules` 中是否有意外的条目，并通过现有的测试机制恢复状态。

## 编写规则

### 测试检查行为，而不是实现

不好：

```python
def test_render(mocker):
    st = mocker.patch("ui.app.st")
    render_page()
    # ничего не проверяем
```

好：

```python
def test_render(mocker):
    st = mocker.patch("ui.app.st")
    render_page()
    st.title.assert_called_once_with("Заголовок")
```

**带 mock 的测试必须断言调用。** 否则它只能证明代码没有崩溃。

### 缺陷测试在修复前必须失败

修复 bug 的顺序：

1. 写一个能复现缺陷的测试。
2. 确认它**失败**。
3. 修复。
4. 确认它通过。

### 场景测试走公开入口

不是通过内部的辅助函数，而是通过人实际使用的东西：页面、API 路由、控制台命令。

### given → when → then 的表述

```python
def test_license_file_is_canonical():
    """given the repository, when LICENSE is opened, then it is canonical."""
```

## 外部进程的测试

如果测试要调用 Node.js、shell 命令或其他进程，请把它包在一个薄的 Python 测试里，使用 `subprocess.run` 并检查 `returncode`。这样就能用同一个 `pytest` 运行它，而不需要单独的运行器。

## 基准快照

公开的 JSON API 由 golden 测试锁定。响应形状的变更只能连同 diff 中的快照更新一起通过 - 否则就是契约回归。

## 测试与产物

测试会在安装根目录中创建运行时目录（默认 `DATA_DIR` 等于根目录）。运行之后请检查工作文件夹是否被弄脏：`__pycache__`、`*.db`、`logs/`、`history/`。

## 提交前检查

```bash
python3 -m ruff check .
python3 -m pytest -q
```

或者用一条命令跑完所有关卡：

```bash
python3 scripts/ci_check.py
```

## 相关章节

- [持续集成](ci.md)
- [架构](architecture.md)
- [DevAgent 工作流程](../agents/dev-agent-workflow.md)
