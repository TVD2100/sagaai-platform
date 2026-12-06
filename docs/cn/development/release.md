---
type: How-to
language: cn
title: 版本发布
description: 文件版本和平台版本如何变更、哈希如何重新计算、清单如何签名。
tags: [release, manifest, versioning, how-to]
---

# 版本发布

[Русский](../../ru/development/release.md) · [English](../../en/development/release.md) · [中文](release.md)

## 两个版本层级

| 对象 | 位置 | 何时变更 |
| --- | --- | --- |
| 文件版本 | `file_versions.json`，文件的记录 | 每次修改文件时 |
| 平台版本 | `core/version.py` | 发布时 |

平台版本是**唯一的来源**：清单从那里读取它，而不是再保存一份可能走样的副本。

## 文件版本

| 变更类型 | 提升哪一位 |
| --- | --- |
| 修复 | patch（`1.0.0` → `1.0.1`） |
| 不破坏契约的新功能 | minor |
| 破坏性变更 | major |

对于系统提示，清单中的版本与文件头中的版本一致。

## 顺序

1. **修改文件。**
2. **提升版本**：更新 `file_versions.json` 中的记录。
3. **重新计算哈希：**

   ```bash
   python3 scripts/verify_manifest.py --fix-hashes
   ```

4. **校验：**

   ```bash
   python3 scripts/verify_manifest.py
   ```

   必须以代码 0 结束。任何错误都是阻塞项。
5. **重新生成签名：**

   ```bash
   python3 scripts/sign_release.py sign file_versions.json
   ```

## 为什么签名是必须的

对 `file_versions.json` 字节的任何改动 - 包括重新计算哈希 - 都会**使现有签名失效**。

在 `main` 渠道上这只是警告，但：

- 使用 `marketplace.require_signature = true` 的安装会拒绝更新；
- `stable` 渠道的镜像也会拒绝。

因此重新生成签名是发布的一部分，而不是可选项。

## 新文件

1. 先把文件纳入 git 历史。
2. 在清单中登记：

   ```bash
   python3 scripts/verify_manifest.py --add path/to/file.md
   ```

3. 按常规顺序重新计算哈希并签名。

被 git 跟踪但不在清单中的文件属于**错误**，会让 CI 变红。

## 平台版本

在发布时变更，而不是每次修改文件时变更：

| 规模 | 提升哪一位 |
| --- | --- |
| 较大的变更集合 | 第二位（`3.6.1` → `3.7.0`） |
| 较小的变更集合 | 第三位（`3.6.1` → `3.6.2`） |

版本变更之后需要同步：

- 清单（`app_version`）；
- README 中的版本行；
- 发布说明（`release_note`）。

## 发布说明

`release_note` 和 `note` 在**行为实质**发生变化时更新：它们会显示在更新界面中。用户不会注意到的修改不需要发布说明。

## 本地例外

有一部分文件只在本地维护：变更日志和维护副本的内部说明。它们既不会进入清单，也不会进入发布 - 既不单个文件，也不作为包。

确切的列表在 `.gitignore` 和校验脚本的例外中。

## 检查清单

- [ ] 已提升修改文件的版本
- [ ] 已重新计算哈希
- [ ] `verify_manifest.py` 以代码 0 结束
- [ ] 已重新生成签名
- [ ] 已提升平台版本（如果这是一次发布）
- [ ] 已更新发布说明
- [ ] 本地例外没有进入发布集合
- [ ] 文档已更新
- [ ] 项目地图已重新生成

## 相关章节

- [持续集成](ci.md)
- [更新](../operations/updates.md)
- [代码结构](code-layout.md)
