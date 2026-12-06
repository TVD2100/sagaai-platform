---
type: How-to
language: cn
title: 备份与恢复
description: SagaAI 数据库快照、恢复、schema 迁移，以及需要手工保存的内容。
tags: [backup, restore, migration, how-to]
---

# 备份与恢复

[Русский](../../ru/operations/backup-restore.md) · [English](../../en/operations/backup-restore.md) · [中文](backup-restore.md)

## 需要保存什么

| 内容 | 位置 | 可恢复吗？ |
| --- | --- | --- |
| `sagaai.db`, `devagent.db` | `<DATA_DIR>/` | 可以，从快照 |
| 加密密钥 | `~/.sagaai/encryption_key` | **不可以** - 没有它密钥无法解密 |
| `history/` | `<DATA_DIR>/` | 只有复制过才能 |
| `orchestrators/`, `assistants/` | `<DATA_DIR>/` | 只有复制过才能 |
| `rag_bases/`, `skills/` | `<DATA_DIR>/` | 只有复制过才能 |
| `personal/`, `agents_data/` | `<DATA_DIR>/` | 只有复制过才能 |
| `connectors/` | `<DATA_DIR>/` | 只有连同密钥才行 |
| `apps/` | 安装根目录 | 只有复制过才能 |

**首要规则：** 没有加密密钥的数据库快照对连接和 API 密钥毫无用处。请把密钥与快照分开保存。

## 数据库快照

```bash
sagaai backup create --label "перед обновлением"
sagaai backup list
```

`create` 用 SQLite 引擎做快照（而不是复制文件），因此即使在写入活跃时快照也是一致的。快照清单为每个成员保存 sha256。

## 恢复

```bash
sagaai backup restore 20261206T0030
```

顺序：

1. 检查平台未在运行。
2. 为当前状态做**保险快照**。
3. 检查待恢复快照的完整性。
4. 替换文件。

平台运行期间，恢复会以代码 **3** 拒绝。

## 迁移

```bash
sagaai migrate --yes
```

顺序：

1. 迁移前的快照（除非指定了 `--no-backup`）。
2. 应用 schema 迁移。
3. 事后完整性检查。

如果某个迁移步骤失败，会执行**自动回滚**。

迁移也会在普通的冷启动时应用：平台不会打开 schema 不匹配的数据库。

## 完整安装快照

控制台命令只覆盖数据库。完整快照通过整体复制 `DATA_DIR` 来完成：

```bash
# при остановленной платформе
tar czf sagaai-full-$(date +%Y%m%d).tar.gz \
  -C "$SAGAAI_DATA_DIR" . \
  -C ~/.sagaai encryption_key
```

请停止平台，以便快照保持一致：处于 WAL 模式的 SQLite 可能在 `-wal` 中还有未合并的数据。

## 恢复完整快照

1. 停止平台。
2. 把归档解包回 `DATA_DIR`。
3. 把密钥文件放回 `~/.sagaai/`。
4. 启动平台 - 迁移会自动应用。
5. 检查：`sagaai doctor --verbose`。

## 频率

| 什么在变化 | 多久一次 |
| --- | --- |
| 对话和设置 | 每天，或在每次重要工作之前 |
| 平台更新之前 | 必须 |
| 数据库迁移之前 | 必须（命令会自动执行） |
| 从市场批量安装之前 | 建议 |

## 回滚单个文件

对于项目文件（不是数据库），使用 DevAgent 的备份历史：

- `show_history(path)` - 文件的版本；
- `restore_backup(path, version)` - 恢复。

智能体每次覆盖文件时都会自动创建备份。

## 相关章节

- [数据布局](data-layout.md)
- [更新](updates.md)
- [故障排查](troubleshooting.md)
