---
type: Reference
language: en
title: Knowledge bases (RAG)
description: Local SagaAI knowledge bases - on-disk layout, chunking, three search modes, tools and limitations.
tags: [rag, knowledge-base, search, reference]
---

# Knowledge bases (RAG)

[Русский](../../ru/knowledge/rag.md) · [English](rag.md) · [中文](../../cn/knowledge/rag.md)

A knowledge base is a local index of your documents. The agent searches it and
receives the relevant fragments instead of the whole corpus.

## Why

- The model's context window is limited, the corpus is not.
- An answer based on your documents is more accurate than one based on the model's general knowledge.
- Data does not go to the provider in full - only the fragments found.

## On-disk layout

```
<DATA_DIR>/rag_bases/<slug>/
├── manifest.json    # метаданные базы
├── files/           # исходные документы
└── index.db         # локальный SQLite-индекс
```

The manifest contains: `id`, `slug`, `name`, `description`, `type`, `provider`,
`embedding_model`, `chunk_size`, `chunk_overlap`, `status`, `search_mode`,
`created_at`, `updated_at`, `rag_slots`.

Statuses: `draft` → `indexing` → `ready` | `error`.

### The slug

The slug is generated from the name: lowercase, everything outside `[a-z0-9_-.]` is replaced
with `_`. An explicitly set slug must contain Latin letters or digits - a Cyrillic
slug is not allowed.

## Create a base

**SETTINGS → Storage** → create. Set a name and a description, upload the
files, start indexing.

## Chunking

Documents are cut into fragments along a hierarchy of units: **paragraph → sentence →
word**. Boundaries are not broken, except for a word longer than the budget.

| Parameter | Default | Constraints |
| --- | --- | --- |
| `chunk_size` | 1500 characters | ≥ 20 |
| `chunk_overlap` | 150 characters | 0 ≤ overlap < chunk_size |

The budget is in **characters**, not tokens. The overlap is set in whole units,
so the actual overlap may be slightly larger than requested.

With `chunk_overlap = 0` no tails are added at all.

## Three search modes

The mode is stored in the manifest and is switched on the "Storage" page.

| Mode | What it does | What it needs |
| --- | --- | --- |
| `bm25` | Its own lexical BM25F over the same `index.db` | Nothing - works offline |
| `vector` | Cosine similarity over the stored vectors | A YandexAI key + Folder ID |
| `hybrid` | Both rankings fused through RRF (k=60) | Keys only for the vector half |

**`bm25` by default.** The reasons: it works offline, is deterministic and needs no
keys - any base is searchable right after creation. Manifests of older versions without the
`search_mode` field keep working.

### BM25F

The chunk body and its context header are indexed as **separate fields**. A term
from the header helps find the right product or section and does not drown out the ranking
of the body.

Text analysis: Unicode tokenisation, lowercasing, `ё → е`; a conservative
stemmer for Cyrillic only; Russian and English stop words.

### Vector mode

The query is vectorised remotely by the `text-search-query` model. The base must be
indexed with embeddings - otherwise vector search yields no result.

### Hybrid mode

With embeddings unavailable it **degrades to pure BM25** instead of failing.

## Context header

A self-describing header is added by the Rag Base Creator skill helper, not by the core:

```
Документ: <относительный путь>
Продукт: <из docs/<product>/ либо YaAgentAI>
Заголовок: <первый H1, иначе имя файла>
Раздел: <H2 → H3>
Фрагмент: 2/5
```

The helper has its own defaults: **1800 characters** and **overlap 0** -
tuned to the token budget of the embedding model.

## Agent tools

### `rag_search`

```
rag_search(slug, query, top_k=5, min_score=0.0)
```

Returns the matching fragments with the source, the chunk position, the identifier and the
score. Unknown argument names produce a structured error with a hint at the
exact signature.

### `rag_get_chunks`

Retrieving specific fragments - by `chunk_ids` or by `source` +
`chunk_indices`. Needed when the found fragment gives no context: neighbouring
positions of the same file are returned without a repeated search.

### `list_rag_bases`

A list of the available bases with the search mode and status. DevAgent sees all bases,
other employees - only the assigned ones.

## Limitations

| Limitation | Details |
| --- | --- |
| There is no extension filter in the core | Everything that decodes as text is indexed |
| Binary files | Not meaningfully indexed - decoded with replacements |
| Empty files | Skipped |
| Index rebuild | On a schema version change the index is rebuilt once |
| Vectorisation | Only for the `vector` and `hybrid` modes |

The supported types are defined by the skill helper, not by the core: `.md` and
`.txt` by default, additional extensions are passed as a parameter.

## The "Storage" page

Allows: creating bases, uploading files, starting indexing, running
a test search, viewing fragments, switching the search mode and deleting
a base.

## Related sections

- [Skills library](skills.md)
- [Documents](documents.md)
- [Marketplace](../platform/marketplace.md)
