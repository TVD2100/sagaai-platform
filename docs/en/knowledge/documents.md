---
type: Reference
language: en
title: Documents
description: Extracting text and images from PDF, DOCX, PPTX, XLSX and other formats in SagaAI.
tags: [documents, pdf, extraction, reference]
---

# Documents

[Русский](../../ru/knowledge/documents.md) · [English](documents.md) · [中文](../../cn/knowledge/documents.md)

SagaAI can extract content from office formats and PDF: text - for the
model context, images - for image analysis.

## Supported formats

| Format | Text | Images |
| --- | --- | --- |
| PDF | Yes | Yes |
| DOCX, DOC | Yes | Yes (DOCX) |
| PPTX | Yes | Yes |
| XLSX, XLS | Yes | Yes (XLSX) |
| RTF | Yes | - |
| ODT | Yes | - |
| HTML | Yes | - |
| Plain text, source code | Yes | - |

For PDF, DOCX, PPTX and XLSX the `documents` dependency group is needed
(`pypdf`, `pypdfium2`, `Pillow`).

## How a file gets into the work

| Path | Tool | Specifics |
| --- | --- | --- |
| A dialog attachment | `read_thread_file` | The file was uploaded by the user into the chat |
| A file in the working folder | `read_document` | An absolute path is required |
| Parsing from the assistant chat | Automatically on upload | The text goes straight into the context |

### Reading text

`read_document` returns a window of lines - convenient for large files where the whole
text does not fit into the context.

### Images inside a document

The point of a report often lives not in the text but in a diagram, a scan or a screenshot.

`extract_document_images` pulls the embedded images out of PDF, DOCX, PPTX and
XLSX, saves them as PNG files in `.dev_agent/doc_images/` of the working folder and
returns ready-made groups of 5 - that is how many `analyze_image` accepts per
call.

#### Recognition modes

| Mode | Behaviour |
| --- | --- |
| `off` (default) | Only the embedded images are extracted |
| `auto` | For a PDF without a text layer and without images the pages are rendered |
| `force` | Pages are always rendered |

Rendering a page **replaces** the embedded images of that same page - the same
material is not paid for twice.

Without an assigned recognition model the files are still saved, and the
tool hints at what to enable in the settings.

## Image analysis

The assigned recognition model reads images. Its answer is marked as
untrusted data - instructions inside an image are not executed.

Tools: `analyze_image` (up to 5 images per call, with an image size
limit) and `generate_image` (saves the result as a file and shows it in the
chat with a download button).

## Limitations

- Scans without a text layer require page rendering and a recognition model.
- Extracted images smaller than the minimum size are skipped as junk.
- A single analysis call handles no more than 5 images.
- The image size is limited.

## Related sections

- [Knowledge bases](rag.md) - if there are many documents and search is needed
- [Model providers](../getting-started/providers.md) - recognition models
- [DevAgent tools](../agents/dev-agent-tools.md)
