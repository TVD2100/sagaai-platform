"""Recoverable shapes of a tool call's arguments.

A call reaches the dispatcher in shapes the model produces but a plain
keyword unpacking refuses: parameters wrapped in one extra level
(``{"args": {...}}``) and a structured parameter sent as the JSON text of
its value. Recognising them is a pure operation on a signature, kept apart
from the executor so the recovery and its limits can be tested on their own.
"""
from __future__ import annotations

import inspect
import json
from typing import Any, Dict, Optional, get_origin

#: Argument names accepted by the tools whose ``**kwargs`` signature cannot
#: say which names are real. Anything else is reported as unexpected.
_ARGS_ALLOWED_NAMES = {
    "get_history_messages": {"indices"},
    "rag_search": {"slug", "query", "top_k", "min_score"},
    "rag_get_chunks": {"slug", "chunk_ids", "source", "chunk_indices"},
    "web_search": {"query", "instructions", "allowed_domains", "search_context_size"},
    "url_fetch": {"url"},
    "run_test": {"code", "path"},
    "run_code": {"code", "path"},
}

#: Keys a model uses when it wraps a call's parameters in one extra level.
_ARG_ENVELOPE_KEYS = ("args", "arguments", "parameters")

#: Annotation spellings that mark a parameter as a JSON container. Both the
#: real types and their string forms are matched, because a module with
#: ``from __future__ import annotations`` hands the annotation over as text.
_STRUCTURED_ANNOTATION_HINTS = (
    "Dict[", "dict[", "Mapping[", "List[", "list[",
    "Sequence[", "Tuple[", "tuple[",
)


def _signature_names(method: Any) -> Optional[set]:
    """Return the keyword names *method* accepts, or None when unknown.

    ``None`` means the signature could not be introspected, so no caller may
    conclude from it that a name is unexpected.
    """
    try:
        sig = inspect.signature(method)
    except (TypeError, ValueError):
        return None
    return {p.name for p in sig.parameters.values()
            if p.kind not in (inspect.Parameter.VAR_POSITIONAL,
                              inspect.Parameter.VAR_KEYWORD)}


def unwrap_arg_envelope(args: Dict[str, Any],
                        accepted: Optional[set] = None) -> Dict[str, Any]:
    """Flatten the extra argument level a model sometimes wraps parameters in.

    The emission ``{"args": {"path": "a.py"}, "note": "x"}`` carries every
    real parameter one level down. Reported as an unexpected name, the call is
    lost - the work included - although nothing about it was wrong. *accepted*
    holds the names the tool really declares: the envelope is flattened only
    when its key is not one of them, so a tool that genuinely takes an
    ``args`` parameter keeps it.
    """
    if not isinstance(args, dict):
        return args
    for key in _ARG_ENVELOPE_KEYS:
        inner = args.get(key)
        if not isinstance(inner, dict) or not inner:
            continue
        if accepted is not None and key in accepted:
            continue
        merged = dict(inner)
        merged.update({k: v for k, v in args.items() if k != key})
        return merged
    return args


def _is_structured_param(param: Any) -> bool:
    """True when *param* is annotated as a JSON object or array."""
    ann = param.annotation
    if ann is inspect.Parameter.empty:
        return False
    if get_origin(ann) is not None:
        return get_origin(ann) in (dict, list, tuple)
    if ann in (dict, list, tuple):
        return True
    if isinstance(ann, str):
        return any(hint in ann for hint in _STRUCTURED_ANNOTATION_HINTS)
    return False


def coerce_structured_args(method: Any, args: Dict[str, Any]) -> Dict[str, Any]:
    """Decode JSON objects and arrays that arrived as strings.

    A parameter typed as a mapping or a sequence is occasionally sent as the
    JSON TEXT of that value, and the tool then fails on an attribute error
    instead of doing its job. Only parameters the method itself declares as
    structured are decoded, and only when the string really is a JSON object
    or array, so an ordinary string parameter is never rewritten.
    """
    if not isinstance(args, dict):
        return args
    try:
        sig = inspect.signature(method)
    except (TypeError, ValueError):
        return args
    for name, param in sig.parameters.items():
        if name not in args or not _is_structured_param(param):
            continue
        value = args[name]
        if not isinstance(value, str):
            continue
        text = value.strip()
        if not text or text[0] not in "{[":
            continue
        try:
            decoded = json.loads(text)
        except (ValueError, TypeError):
            continue
        if isinstance(decoded, (dict, list)):
            args = dict(args)
            args[name] = decoded
    return args


def normalize_tool_args(method: Any, args: Dict[str, Any]) -> Dict[str, Any]:
    """Apply both recoverable shapes to one call's arguments.

    Used by every dispatcher before validation, so a call the model emitted
    correctly but in a wrapped or stringified form is not refused as a naming
    mistake.
    """
    return coerce_structured_args(method, unwrap_arg_envelope(args, _signature_names(method)))
# SPDX-FileCopyrightText: 2026 SagaAI Platform, Deinekin T.V.
# SPDX-License-Identifier: PolyForm-Noncommercial-1.0.0
