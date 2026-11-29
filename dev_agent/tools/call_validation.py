"""Refusals of a tool call that must not reach the tool method.

The dispatcher decides what a call may do and never performs it, so the
checks that only produce a refusal live here: an argument name the method
does not declare, and a comment that cannot be decoded. Keeping them apart
from the executor lets the rules be tested on their own.
"""
from __future__ import annotations

from typing import Any, Dict, Optional

from .args import _UNKNOWN_ARGS_ERROR, _unknown_args, _usage_string


def reject_unknown_args(tool_name: str, method: Any,
                        args: Dict[str, Any]) -> Optional[Dict[str, Any]]:
    """Return the refusal of a call that names undeclared arguments, or None.

    The refusal carries the offending names and the real usage, so the caller
    fixes the call instead of guessing from a TypeError.
    """
    unknown = _unknown_args(method, args)
    if not unknown:
        return None
    return {
        "ok": False,
        "error": _UNKNOWN_ARGS_ERROR.format(
            tool=tool_name, unknown=", ".join(sorted(unknown))
        ),
        "unknown_args": sorted(unknown),
        "suggestion": _usage_string(tool_name, method),
    }
# SPDX-FileCopyrightText: 2026 SagaAI Platform, Deinekin T.V.
# SPDX-License-Identifier: PolyForm-Noncommercial-1.0.0
