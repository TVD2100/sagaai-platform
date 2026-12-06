---
type: Explanation
language: cn
title: 架构
description: SagaAI 的分层、依赖方向、传输无关内核和关键架构决策。
tags: [architecture, design, explanation]
---

# 架构

[Русский](../../ru/development/architecture.md) · [English](../../en/development/architecture.md) · [中文](architecture.md)

所有子系统的详细说明见 [ARCHITECTURE.md](../../../ARCHITECTURE.md)。这里讲的是第一次修改之前需要理解的内容。

## 分层

```
dev_agent              агентный цикл, инструменты, память задач
      ↓
core.orchestration     запуск прогонов, делегирование, лимиты
      ↓
core.gateway           транспортно-нейтральный вход в ядро
      ↓
server/    sagaai/    ui/     три транспорта
```

**依赖方向由测试检查。** 反向导入是缺陷，而不是风格上的苛求。

## 三种传输，一个内核

| 传输方式 | 包 | 特点 |
| --- | --- | --- |
| Web 界面 | `ui/` | Streamlit |
| HTTP API | `server/` | FastAPI、pydantic |
| 控制台 | `sagaai/` | 不依赖 Streamlit 和 HTTP 栈 |

`core.gateway` 不导入其中任何一个。因此：

- 同一个请求的响应与传输方式无关，始终一致；
- 响应的形状由模型声明，而不是在每一侧按键拼装；
- 公开的 JSON 由 golden 测试锁定，只能连同 diff 中的快照一起变更。

## 运行一次执行

1. 传输层创建请求并把它交给 `core.gateway`。
2. Gateway 解析员工、校验作用域、组装配置。
3. `core.orchestration` 创建运行、应用限额、维护注册表。
4. `dev_agent` 执行步骤循环：模型 → 工具 → 结果。
5. 步骤事件返回给传输层用于显示。

## 存储

两个 SQLite 数据库：

| 数据库 | 内容 | 为什么分开 |
| --- | --- | --- |
| `sagaai.db` | 助手、配置、计划任务、市场 | 读取频繁 |
| `devagent.db` | 仅员工的对话 | 写入密集 |

这种划分让员工的往来消息可以被写入，而不阻塞其余内容的读取。

Schema 由 Alembic 修订版本在统一驱动下维护。平台不会打开 schema 不匹配的数据库。

## 文件即事实来源

员工、助手、知识库、技能和连接都以**文件夹**形式存放在 `DATA_DIR` 下。数据库对它们建立索引，但并不取代它们。

结论：

- 删除文件夹就意味着删除实体；
- 导出就是复制文件夹；
- 市场安装和更新的是文件，而不是数据库中的行。

## 关键决策

### HTTP API 使用单进程

运行注册表、准入池和取消标志都存放在进程内存中。第二个进程会带来无法到达运行的取消和翻倍的限额 - 而且不会产生任何错误。因此工作进程严格只有一个，并由实例锁来保证。

### 必须使用可编辑安装（editable）

数据目录是根据 `core` 包的父目录计算出来的。在 wheel 模式下那是 `site-packages`，平台会启动起来却没有内置员工。因此只支持 `pip install -e .`。

### 传输无关的 gateway

内核没有被写成“UI 逻辑加一层薄薄的 API 包装”，而是被抽到单独的一层。这在起步时更贵，而每增加一种新传输方式时都更便宜。

### 命令分类器用正则而不是 AST

这是一个有意的折中：用速度和没有误拒绝换取对边界（沙箱）的依赖。这个折中是被记录下来的，而不是被隐藏的 - 见[安全](../operations/security.md)。

## 架构检查

| 检查内容 | 位置 |
| --- | --- |
| 导入方向 | 导入测试 |
| gateway 契约 | golden 测试 |
| 数据库 schema 与迁移 | schema 测试 |
| core 中没有 Streamlit | 导入测试 |
| 类型预算 | `pyright_budget.json` |
| 大文件的规模 | `refactor_budget.json` |

## 相关章节

- [代码结构](code-layout.md)
- [测试](testing.md)
- [ARCHITECTURE.md](../../../ARCHITECTURE.md) - 完整说明
