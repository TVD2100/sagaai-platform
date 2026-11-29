"""Reading a file back and reporting whether it matches expected content.

``verify_file`` answers a question rather than performing an action, so the
reading and the comparison live here, apart from the tool class. The caller
keeps a thin method that resolves nothing and only formats the result.
"""
from __future__ import annotations

from typing import Any, Dict, List, Optional


def verify_file_result(cfg: Any, path: str,
                       expected_substrings: Optional[List[str]] = None,
                       unexpected_substrings: Optional[List[str]] = None) -> Dict[str, Any]:
    """Read *path* and report which expected substrings are present or missing.

    The check itself is the answer, so a negative OUTCOME is still a
    successful call: ``ok`` reports that the file was read and compared, while
    ``verdict``/``match`` carry the outcome. Reporting a mismatch as a tool
    failure made the loop treat a valid answer as a broken tool and advise
    abandoning it.
    """
    try:
        src = cfg.resolve_in_project(path)
    except ValueError as e:
        return {"ok": False, "error": str(e)}
    if not src.exists():
        return {"ok": False, "error": f"File not found: {path}"}
    if not src.is_file():
        return {"ok": False, "error": f"Not a regular file: {path}"}
    try:
        text = src.read_text(encoding=cfg.DEFAULT_ENCODING)
    except UnicodeDecodeError as e:
        return {
            "ok": False,
            "path": cfg.to_project_relative(path),
            "error": f"File is not valid UTF-8 text (decode error at byte {e.start}).",
        }
    except OSError as e:
        return {"ok": False,
                "path": cfg.to_project_relative(path),
                "error": f"Read failed: {e}"}

    missing = [s for s in (expected_substrings or []) if s not in text]
    present_unexpected = [s for s in (unexpected_substrings or []) if s in text]
    matched = not missing and not present_unexpected
    return {
        "ok": True,
        "verdict": "match" if matched else "mismatch",
        "match": matched,
        "path": cfg.to_project_relative(path),
        "total_lines": len(text.split("\n")),
        "bytes": len(text.encode(cfg.DEFAULT_ENCODING)),
        "missing_expected": missing,
        "present_unexpected": present_unexpected,
    }
# SPDX-FileCopyrightText: 2026 SagaAI Platform, Deinekin T.V.
# SPDX-License-Identifier: PolyForm-Noncommercial-1.0.0
