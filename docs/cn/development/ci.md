---
type: Reference
language: cn
title: 持续集成
description: scripts/ci_check.py 和 SagaAI CI 检查什么 - 质量关卡、预算、检查组成。
tags: [ci, quality, reference]
---

# 持续集成

[Русский](../../ru/development/ci.md) · [English](../../en/development/ci.md) · [中文](ci.md)

所有质量关卡都集中在**一个脚本**里，这样本地和服务器上的运行就不可能产生分歧。

```bash
python3 scripts/ci_check.py
```

同一个脚本由 GitHub Actions 在每次向 `main` 推送以及每个 pull request 时调用。

## 检查

| 检查 | 作用 |
| --- | --- |
| `ruff` | 按 `ruff.toml` 配置执行的代码检查 |
| `types` | 以 `basic` 模式运行的 Pyright，对照发现数预算 |
| `budget` | 大文件的结构预算 |
| `manifest` | 版本清单校验 |
| `lock` | 依赖与 lock 文件的一致性 |
| `tests` | 用一个进程跑完整个测试集 |

## 用法

```bash
python3 scripts/ci_check.py --list           # имена проверок
python3 scripts/ci_check.py --only ruff      # подмножество
python3 scripts/ci_check.py --only tests
```

## 预算而不是零

有两项检查维持的不是零发现，而是**预算**：

### `pyright_budget.json`

类型检查的发现数可以下降，但不能上升。预算允许在不做几千行重构的情况下继续工作，但不允许退化。

降低预算是既定的方向。

### `refactor_budget.json`

大文件的结构预算：文件大小超过预算是一个需要拆分的信号，而不是禁令。

## 代码检查

```bash
python3 -m ruff check .
python3 -m ruff format --check --diff .
```

配置在根目录的 `ruff.toml`。不要用命令行标志覆盖规则：项目的配置是唯一的权威。

新代码中的违规要被修正，而不是被压制。`# noqa` 只有在带有规则代码和原因时才可接受。

**自动格式化只应用于任务本来就会修改的文件。**

## 清单

```bash
python3 scripts/verify_manifest.py
```

检查每个已发布的文件都已登记，版本和 sha256 是最新的。文件不在清单中属于**错误**，而不是警告：CI 会变红。

## 依赖

检查 `requirements.txt` 中声明的版本范围是否与 `requirements.lock` 以及代码中的最小值注册表一致。

重建 lock：

```bash
pip-compile --generate-hashes -o requirements.lock \
    requirements.txt requirements-api.txt
```

必须在 **Python 3.12** 下重建 - 与 CI 运行的版本相同。

## 失败时怎么办

| 检查 | 典型原因 |
| --- | --- |
| `ruff` | 风格、未使用的导入、过长的行 |
| `types` | 超出预算 - 新的类型检查发现 |
| `budget` | 文件增长超出结构预算 |
| `manifest` | 新文件未登记或哈希过期 |
| `lock` | 修改了版本范围但没有重建 lock |
| `tests` | 先检查隔离，再检查代码 |

## 相关章节

- [测试](testing.md)
- [版本发布](release.md)
- [代码结构](code-layout.md)
