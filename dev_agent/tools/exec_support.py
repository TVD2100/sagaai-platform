"""Helpers of the execution tools: script reading, redaction, park payloads.

``exec.py`` owns the execution path itself; everything that prepares its
inputs or shapes its outputs lives here, so the tool module stays small
enough for the structural budget to measure meaningfully.

Two helpers carry a security decision rather than a formatting one:

* ``read_script_text`` refuses binary and oversized files instead of decoding
  them - the analysed text must be exactly what the interpreter will see;
* ``redact_secrets`` removes credential-looking values from the output, since
  a tool result travels into the conversation and to the provider.
"""
from __future__ import annotations

import os
import tempfile
from pathlib import Path
from typing import Any, Dict, Optional, Tuple

from core.secret_redaction import redact_secrets as redact_secrets

from .. import config

#: Upper bound for a script read from ``path``. Larger files are refused:
#: analysing a huge blob is not useful and the caller gets a clear reason.
MAX_SCRIPT_BYTES = 512 * 1024


def read_script_text(path: Path) -> Tuple[Optional[str], Optional[str]]:
    """Return the text of a project script, or an error message.

    Binary content and oversized files are refused instead of being decoded:
    the analysed text must be exactly what the interpreter will see.
    """
    try:
        size = path.stat().st_size
    except FileNotFoundError:
        return None, f"Script file not found: {path.name}"
    except OSError as exc:
        return None, f"Cannot read the script: {exc}"
    if size > MAX_SCRIPT_BYTES:
        return None, (
            f"The script is {size} bytes; the limit for an analysed script is "
            f"{MAX_SCRIPT_BYTES} bytes. Split it or run it through a test file."
        )
    try:
        raw = path.read_bytes()
    except OSError as exc:
        return None, f"Cannot read the script: {exc}"
    if b"\x00" in raw:
        return None, (
            "The file looks binary (NUL bytes). Analysing and running a binary "
            "file is refused; use a text script or a dedicated tool."
        )
    try:
        return raw.decode("utf-8"), None
    except UnicodeDecodeError:
        return raw.decode("utf-8", errors="replace"), None


def subject_for_analysis(code: Optional[str], path: Optional[str]) -> Tuple[str, str, Optional[Path]]:
    """Return the text to analyse, the label used in the dialog and the path.

    ``path`` mode is analysed through the file content, so the analysed text
    and the executed text are the same bytes.
    """
    if code is not None:
        return str(code), "", None
    target = config.resolve_in_project(path or "")
    text, error = read_script_text(target)
    if text is None:
        raise ValueError(error or "Cannot read the script")
    return text, text, target


def confirmation_result(tool: str, assessment, *, path: Optional[Path] = None,
                        code_hash: str = "") -> Dict[str, Any]:
    """Build the parked-run payload for a dangerous call."""
    payload = assessment.to_dict()
    if path is not None:
        payload["script_path"] = str(path)
    return {
        "ok": False,
        "confirmation_required": True,
        "tool": tool,
        "danger_assessment": payload,
        "code_hash": code_hash,
        "error": (
            "This execution requires user confirmation before it runs. "
            "The agent loop will stop and show a confirmation dialog."
        ),
    }


def blocked_result(floor) -> Dict[str, Any]:
    """Build the result of an operation the deny floor refuses outright.

    The refusal is not a confirmation request: no answer can make a
    destructive operation safe, so the payload tells the caller what was
    refused and that repeating it in another spelling will not help.
    """
    return {
        "ok": False,
        "blocked": True,
        "error_code": "blocked_operation",
        "error": (
            "This operation is refused in every configuration: it destroys "
            "data or the machine itself, so no confirmation can make it "
            "safe. Reasons: " + "; ".join(floor.reasons)
        ),
        "danger_reasons": list(floor.reasons),
        "next_action": (
            "Do not retry the same command and do not try to spell it "
            "differently. Use a bounded alternative that touches only the "
            "paths this task owns."
        ),
    }


def inline_command(code: str, encoding: str, env: Optional[Dict[str, str]] = None):
    """Write *code* to a temp file; return ``(path to remove, argv)``.

    The file goes into the child's own temporary directory when it has one.
    A sandbox mounts a private tree over ``/tmp``, so a snippet written to
    the system path would not exist for the process that must open it: the
    run would fail with "can't open file" instead of executing the code.
    """
    directory = str((env or {}).get("TMPDIR") or "") or None
    handle = tempfile.NamedTemporaryFile("w", suffix=".py", delete=False,
                                         encoding=encoding, dir=directory)
    try:
        handle.write(code)
        return handle.name, [__import__("sys").executable, handle.name]
    finally:
        handle.close()


def script_command(tool: str, target) -> list:
    """Return the argv that runs a project script or a pytest file.

    The cache provider is switched off: pytest writes ``.pytest_cache`` next
    to the rootdir, and a test run must not leave a new untracked directory
    in the project it was only asked to check.
    """
    executable = __import__("sys").executable
    if tool == "run_test":
        return [executable, "-m", "pytest", "-q", "-p", "no:cacheprovider",
                str(target)]
    return [executable, str(target)]


def subprocess_cwd() -> str:
    """Return the cwd for child processes spawned by run_test / run_code.

    In the empty state the neutral folder (created on demand) is used, so a
    child process can never inherit a neighbouring dialog's real project.
    Otherwise the active project root.
    """
    if not bool(getattr(config, "WORKSPACE_SELECTED", True)):
        try:
            return str(config.ensure_neutral_root())
        except OSError:
            pass
    return str(config.PROJECT_ROOT)


def result_payload(result: Dict[str, Any], tool: str, timeout_s: int,
                   code_hash: str) -> Dict[str, Any]:
    """Turn a child-process result into the tool result sent to the model."""
    from ..sandbox_proc import split_for_display

    out, out_cut = split_for_display(redact_secrets(result.get("stdout", "")))
    err, err_cut = split_for_display(redact_secrets(result.get("stderr", "")))
    payload: Dict[str, Any] = {
        "ok": bool(result.get("ok")),
        "returncode": result.get("returncode"),
        "stdout": out,
        "stderr": err,
        "duration_ms": result.get("duration_ms", 0),
        "truncated": bool(result.get("truncated") or out_cut or err_cut),
        "log_path": result.get("log_path", ""),
        "code_hash": code_hash,
    }
    if result.get("timed_out"):
        payload["ok"] = False
        payload["timed_out"] = True
        payload["error"] = (
            f"{tool} timed out after {timeout_s}s. The whole process tree "
            "was stopped; the output above is what it managed to print."
        )
    return payload


def script_log_path(tool: str) -> Path:
    """Return a per-run log path under the platform runtime directory."""
    base = Path(tempfile.gettempdir()) / "sagaai-logs"
    return base / f"{tool}-{os.getpid()}-{id(object())}.log"

# SPDX-FileCopyrightText: 2026 SagaAI Platform, Deinekin T.V.
# SPDX-License-Identifier: PolyForm-Noncommercial-1.0.0
