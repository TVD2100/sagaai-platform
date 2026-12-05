# -*- coding: utf-8 -*-
"""Managed-document reading for the workspace layer.

``PROJECT_MAP.md`` grows with the project and can exceed the tool-result cap,
in which case a caller sees only its head and tail and loses the middle
silently. Reading carries an explicit line window instead, so a large document
stays readable in full through repeated calls.
"""
from __future__ import annotations

from typing import Any, Dict, Optional

from . import config


def _doc_mapping() -> Dict[str, Any]:
    """Return the document key to file mapping resolved at call time."""
    return {
        "map": config.PROJECT_MAP_FILE,
        "agent": config.AGENT_FILE,
        "spec": config.AGENT_FILE,
        "architecture": config.ARCHITECTURE_FILE,
        "changelog": config.CHANGELOG_FILE,
        "readme": config.README_FILE,
    }


def read_document(doc: str, offset: Optional[int] = None,
                  limit: Optional[int] = None) -> Dict[str, Any]:
    """Read a managed project document, optionally as a line window.

    Args:
        doc: One of map, agent (alias spec), architecture, changelog, readme.
        offset: 1-based first line of the window; None starts at line 1.
        limit: Maximum number of lines to return; None reads to the end.

    Returns:
        ``ok`` plus either the whole ``content`` or the numbered window with
        ``offset``, ``returned_lines``, ``total_lines`` and ``remaining``. Line
        numbers in a window are absolute, so successive calls line up.
    """
    target = _doc_mapping().get(doc)
    if target is None:
        return {"ok": False,
                "error": f"Unknown doc: {doc}. Use map|agent|architecture|changelog|readme "
                         "('spec' is a legacy alias of 'agent')."}
    for name, value in (("offset", offset), ("limit", limit)):
        if value is not None and (not isinstance(value, int) or value < 1):
            return {"ok": False, "error": f"{name} must be an integer >= 1."}
    if not target.exists():
        return {"ok": False, "exists": False, "error": f"Document not found: {doc}"}
    try:
        content = target.read_text(encoding=config.DEFAULT_ENCODING)
    except OSError as e:
        return {"ok": False, "error": str(e)}
    result: Dict[str, Any] = {
        "ok": True, "exists": True, "doc": doc, "path": str(target),
    }
    if offset is None and limit is None:
        result["content"] = content
        result["total_lines"] = len(content.split("\n"))
        return result
    lines = content.split("\n")
    total = len(lines)
    start = min((offset or 1) - 1, total)
    end = total if limit is None else min(total, start + limit)
    window = lines[start:end]
    result["total_lines"] = total
    result["offset"] = start + 1
    result["returned_lines"] = len(window)
    result["remaining"] = total - end
    result["content"] = "\n".join(
        f"{start + i + 1}|{line}" for i, line in enumerate(window)
    )
    return result


# SPDX-FileCopyrightText: 2026 SagaAI Platform, Deinekin T.V.
# SPDX-License-Identifier: PolyForm-Noncommercial-1.0.0
