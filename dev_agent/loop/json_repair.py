# -*- coding: utf-8 -*-
"""
dev_agent.loop.json_repair -- recovering JSON the model did not emit cleanly.

A tool call is a JSON object, but a model does not always produce one: braces
may stay unbalanced, a string value may carry raw newlines, an escape may be
doubled or a long call may be cut off mid-object. This module is the repair
path for that text, ordered from the cheapest interpretation to the most
aggressive: the balanced-object scan, the lenient parser, the layered cascade
(bracket, brace, escape and newline fixes applied one at a time) and the
recovery of truncated calls. When every layer fails, the diagnostics assembled
here explain what was wrong with each block, so the caller can show or log a
usable message instead of a bare parse error.

Everything here is pure text processing: no I/O, no loop state, so each repair
rule is testable on its own string.
"""
from __future__ import annotations

import json
import re
from typing import Any, Dict, List, Optional


def _extract_balanced_json_objects(text: str) -> List[str]:
    objects: List[str] = []
    depth = 0
    start = -1
    in_string = False
    escape = False
    for i, ch in enumerate(text):
        if in_string:
            if escape:
                escape = False
            elif ch == "\\":
                escape = True
            elif ch == '"':
                in_string = False
            continue
        if ch == '"':
            in_string = True
        elif ch == "{":
            if depth == 0:
                start = i
            depth += 1
        elif ch == "}":
            if depth > 0:
                depth -= 1
                if depth == 0 and start != -1:
                    objects.append(text[start : i + 1])
                    start = -1
    return objects


def _unbalanced_json_details(raw: str) -> Dict[str, Any]:
    """Analyse *raw* for unclosed JSON constructs.

    Walks the text once, honouring string literals and escape sequences, and
    reports the remaining brace/bracket depth and whether a string literal
    was left open. Used to enrich truncated/unbalanced diagnostics with the
    CONCRETE unclosed constructs instead of a generic failure label.
    """
    brace_depth = 0
    bracket_depth = 0
    in_string = False
    escape = False
    for ch in raw:
        if in_string:
            if escape:
                escape = False
            elif ch == "\\":
                escape = True
            elif ch == '"':
                in_string = False
            continue
        if ch == '"':
            in_string = True
        elif ch == "{":
            brace_depth += 1
        elif ch == "}":
            if brace_depth > 0:
                brace_depth -= 1
        elif ch == "[":
            bracket_depth += 1
        elif ch == "]":
            if bracket_depth > 0:
                bracket_depth -= 1
    return {
        "brace_depth": brace_depth,
        "bracket_depth": bracket_depth,
        "unterminated_string": in_string,
        "has_content": bool(raw.strip()),
    }


def _unclosed_summary(details: Dict[str, Any]) -> str:
    """Human-readable list of the unclosed constructs found by
    _unbalanced_json_details, or a fallback note for a clean cut."""
    parts: List[str] = []
    if details["unterminated_string"]:
        parts.append("unterminated string literal")
    if details["brace_depth"]:
        parts.append(f"unclosed brace depth {details['brace_depth']}")
    if details["bracket_depth"]:
        parts.append(f"unclosed bracket depth {details['bracket_depth']}")
    if parts:
        return "unclosed constructs: " + ", ".join(parts)
    return "no unbalanced braces/quotes, the fence itself was cut off"


def _repair_unclosed_braces(raw: str) -> Optional[str]:
    """Return *raw* with missing closing braces appended, or None.

    Applies ONLY when the single structural problem is unclosed brace
    depth outside string literals: no unterminated string, no unbalanced
    brackets, and the patched text must parse into a valid tool-call
    object. Any other damage is left untouched so the caller keeps its
    normal diagnostics path.
    """
    if '"tool"' not in raw or "{" not in raw or raw.find("{") > raw.find('"tool"'):
        return None
    details = _unbalanced_json_details(raw)
    if (details["unterminated_string"] or not details["has_content"]
            or details["bracket_depth"] or details["brace_depth"] <= 0):
        return None
    repaired = raw + ("}" * details["brace_depth"])
    obj = _json_loads_lenient(repaired)
    if obj is None:
        return None
    if _normalize_call(obj) is None:
        return None
    return repaired


def split_fenced_blocks(text: str, paired_only: bool = False) -> List[str]:
    """Return the bodies of fenced blocks, ignoring fences inside JSON strings.

    A call that writes a file body may carry a fenced snippet INSIDE a string
    value. Scanning for the first closing fence cuts the block at that inner
    fence, and the call - often a long ``propose_file`` - is lost whole. The
    scan therefore tracks the string/escape state of the body: only a fence
    outside a string literal closes the block, and a fence opening a block
    without the tool marker keeps the old first-fence behaviour so ordinary
    markdown code samples are not merged.

    A block whose closing fence never arrives (a truncated emission) runs to
    the end of the text and is returned as one block, so the truncation
    diagnostics still see it. The execution scan passes *paired_only*: a tail
    without its closing fence is a cut-off emission, and running whatever JSON
    survived inside it would execute a call the model never finished sending.
    """
    fence = "`" * 3
    blocks: List[str] = []
    if fence not in text:
        return blocks
    position = 0
    length = len(text)
    while position < length:
        start = text.find(fence, position)
        if start == -1:
            break
        body_start = start + len(fence)
        cursor = body_start
        while cursor < length and (text[cursor].isalnum() or text[cursor] in "_-+"):
            cursor += 1
        if cursor < length and text[cursor] == "\r":
            cursor += 1
        if cursor < length and text[cursor] == "\n":
            cursor += 1
        head = text[cursor:cursor + 400]
        track_strings = '"tool"' in head
        close = -1
        in_string = False
        escape = False
        scan = cursor
        while scan < length:
            ch = text[scan]
            if in_string:
                if escape:
                    escape = False
                elif ch == "\\":
                    escape = True
                elif ch == '"':
                    in_string = False
                scan += 1
                continue
            if track_strings and ch == '"':
                in_string = True
                scan += 1
                continue
            if text.startswith(fence, scan):
                close = scan
                break
            scan += 1
        if close == -1:
            if paired_only:
                # A cut-off tail is not a block to execute: the model was still
                # emitting it. Only the diagnostics read it, through the
                # default mode of this scan.
                break
            # The block runs to the end of the message. A fence at the very end
            # is still the closing one: leaving it in the body would append it
            # to the last string argument and make the recovered call differ
            # from the same block read by the truncated-tail scan.
            body = text[cursor:]
            if body.endswith(fence):
                body = body[:-len(fence)]
            blocks.append(body)
            break
        blocks.append(text[cursor:close])
        position = close + len(fence)
    return blocks


def _escape_raw_newlines_in_strings(text: str) -> str:
    """Escape RAW newline characters inside JSON string literals.

    LLMs frequently emit multi-line new/content values with literal
    line breaks; json.loads then fails. This helper converts raw
    newlines inside strings into escaped sequences, restoring valid
    JSON. Already-escaped sequences are left untouched.
    """
    out: List[str] = []
    in_string = False
    escape = False
    for ch in text:
        if in_string:
            if escape:
                out.append(ch)
                escape = False
            elif ch == '\\':
                out.append(ch)
                escape = True
            elif ch == '"':
                in_string = False
                out.append(ch)
            elif ch == '\n':
                out.append('\\n')
            elif ch == '\r':
                continue  # normalize CRLF to LF
            else:
                out.append(ch)
        else:
            if ch == '"':
                in_string = True
            out.append(ch)
    return "".join(out)


def _repair_stray_bracket(raw: str) -> Optional[str]:
    """Remove ONE stray closing bracket near the JSON error position.

    LLMs frequently emit an extra ``]``/``}`` right after a fully closed
    nested construct. json.loads then fails with "Expecting ',' delimiter"
    exactly at the extra bracket. We delete the bracket at (or adjacent to)
    the reported error position and require the result to parse STRICTLY
    into a valid tool call, so accidental damage is rejected.
    """
    if '"tool"' not in raw or "{" not in raw:
        return None
    try:
        json.loads(raw)
        return None  # already valid; nothing to repair
    except json.JSONDecodeError as exc:
        err_pos = exc.pos
    for shift in (0, -1, 1, -2):
        pos = err_pos - 1 + shift
        if 0 <= pos < len(raw) and raw[pos] in "]}":
            trial = raw[:pos] + raw[pos + 1:]
            try:
                obj = json.loads(trial)
            except json.JSONDecodeError:
                continue
            if _normalize_call(obj) is not None:
                return trial
    return None


def _collapse_value_escapes(obj: Any) -> Any:
    """Collapse double-escaped sequences inside the STRING VALUES of *obj*.

    After repairing over-escaped JSON the parsed values may still contain
    backslash-quote and backslash-n/t/r artifacts (the second escaping
    level). This recursive walk restores the intended plain characters.
    Only repaired calls reach this helper - valid JSON is never touched.
    """
    if isinstance(obj, dict):
        return {k: _collapse_value_escapes(v) for k, v in obj.items()}
    if isinstance(obj, list):
        return [_collapse_value_escapes(v) for v in obj]
    if isinstance(obj, str):
        out = obj
        for _ in range(3):  # tolerate up to triple over-escaping
            nxt = (out.replace('\\"', '"')
                      .replace('\\n', '\n')
                      .replace('\\t', '\t')
                      .replace('\\r', '\r'))
            if nxt == out:
                break
            out = nxt
        return out
    return obj


def _unescape_json_string_body(raw: str) -> str:
    """Decode backslash escapes the way a JSON string interior does.

    Handles \\" \\n \\t \\r \\b \\f \\/ \\\\ and \\uXXXX pairs WITHOUT touching
    non-ASCII characters (codecs' unicode_escape would corrupt Cyrillic).
    Unknown escapes are kept literally. Used to recover tool-call bodies
    the model emitted one escaping level too deep.
    """
    simple = {'"': '"', '\\': '\\', 'n': '\n', 't': '\t',
              'r': '\r', 'b': '\b', 'f': '\f', '/': '/'}
    out: List[str] = []
    i, n = 0, len(raw)
    while i < n:
        ch = raw[i]
        if ch == '\\' and i + 1 < n:
            nxt = raw[i + 1]
            if nxt in simple:
                out.append(simple[nxt])
                i += 2
                continue
            if nxt == 'u':
                hex4 = raw[i + 2:i + 6]
                if len(hex4) == 4 and all(h in '0123456789abcdefABCDEF' for h in hex4):
                    out.append(chr(int(hex4, 16)))
                    i += 6
                    continue
            out.append(ch)
            out.append(nxt)
            i += 2
            continue
        out.append(ch)
        i += 1
    return ''.join(out)


def _try_layer_parse_chain(text: str) -> Optional[Any]:
    """Strict-parse helper for the cascade layers.

    Parses *text* directly; on failure removes one stray bracket near the
    error position and retries. The result is verified as a tool call and
    string values get the double-escape collapse."""
    try:
        obj = json.loads(text)
    except json.JSONDecodeError:
        fixed = _repair_stray_bracket(text)
        if fixed is None:
            return None
        try:
            obj = json.loads(fixed)
        except json.JSONDecodeError:
            return None
    obj = _collapse_value_escapes(obj)
    if _normalize_call(obj) is not None:
        return obj
    return None


def _json_repair_cascade(raw: str) -> Optional[Any]:
    """Layered repair for tool-call JSON emitted with systematic damage.

    Tries, in order: strict parse (idempotence for recursive calls),
    stray-bracket deletion at the reported error position, whole-body
    JSON-string-interior unescape (quotes/newlines escaped one level too
    deep), and JSON-string wrap decoding. Every candidate must parse
    STRICTLY into a valid tool call and gets its string values collapsed.
    Valid JSON passes through untouched."""
    if "{" not in raw or "tool" not in raw:
        return None

    # Layer 0: already-valid tool calls return as-is (recursive calls).
    try:
        obj = json.loads(raw)
    except json.JSONDecodeError:
        obj = None
    if isinstance(obj, dict) and _normalize_call(obj) is not None:
        return obj

    # Layer 1: one stray closing bracket at/near the reported position.
    fixed = _repair_stray_bracket(raw)
    if fixed is not None:
        obj = _collapse_value_escapes(json.loads(fixed))
        if _normalize_call(obj) is not None:
            return obj

    # Layer 2: whole-body JSON-string-interior unescape (escaped quotes,
    # escaped newlines, escaped tabs). Real emissions can be TWO escaping
    # levels deep (a backslash before every structural quote): try one and
    # two unescape passes, each followed by raw-newline repair and a strict
    # parse gated by a valid-tool-call shape.
    body = raw
    for _pass in (1, 2, 3):
        body = _unescape_json_string_body(body)
        if body == raw:
            break
        nl_fixed = _escape_raw_newlines_in_strings(body)
        obj = _try_layer_parse_chain(nl_fixed)
        if obj is not None:
            return obj

    # Layer 3: the block is a JSON string encoding the whole call.
    stripped = raw.strip()
    try:
        decoded = json.loads(stripped)
    except (json.JSONDecodeError, ValueError):
        decoded = None
    if isinstance(decoded, str) and decoded.strip() and decoded != raw:
        return _json_repair_cascade(decoded)

    return None


def _json_loads_lenient(raw: str) -> Optional[Any]:
    """json.loads with layered repair for LLM-emitted tool-call JSON.

    Order: strict parse (valid JSON passes through untouched), raw-newline
    repair (existing behaviour), then the _json_repair_cascade layers
    (stray bracket removal, whole-text escape collapse, JSON-string wrap
    decode). Recovered calls already have value-level double escapes
    collapsed."""
    try:
        return json.loads(raw)
    except json.JSONDecodeError:
        repaired = _escape_raw_newlines_in_strings(raw)
        if repaired != raw:
            try:
                return json.loads(repaired)
            except json.JSONDecodeError:
                pass
    return _json_repair_cascade(raw)


def _fence_positions(text: str) -> List[int]:
    """Return the offsets of fences that sit OUTSIDE a JSON string value.

    A call whose argument is a file body may quote a fenced snippet inside a
    string. Counting every fence mark then sees an odd number and reports the
    call as truncated, even though the emission is complete. The scan follows
    the string/escape state of a block that carries the tool marker and skips
    the fences it finds inside a value.
    """
    fence = "`" * 3
    positions: List[int] = []
    length = len(text)
    cursor = 0
    while cursor < length:
        found = text.find(fence, cursor)
        if found == -1:
            break
        positions.append(found)
        body_start = found + len(fence)
        scan = body_start
        while scan < length and (text[scan].isalnum() or text[scan] in "_-+"):
            scan += 1
        if scan < length and text[scan] == "\r":
            scan += 1
        if scan < length and text[scan] == "\n":
            scan += 1
        if '"tool"' not in text[scan:scan + 400]:
            cursor = body_start
            continue
        in_string = False
        escape = False
        while scan < length:
            ch = text[scan]
            if in_string:
                if escape:
                    escape = False
                elif ch == "\\":
                    escape = True
                elif ch == chr(34):
                    in_string = False
                scan += 1
                continue
            if ch == chr(34):
                in_string = True
                scan += 1
                continue
            if text.startswith(fence, scan):
                positions.append(scan)
                cursor = scan + len(fence)
                break
            scan += 1
        else:
            cursor = length
    return positions


def _truncated_tool_json_segments(text: str) -> List[str]:
    """Return tail segments that look like TRUNCATED fenced tool-call JSON.

    A block whose closing fence was cut off by a token-limited emission is
    invisible to the paired-block scan. Detected here by an odd number of
    STRUCTURAL fence marks (fences inside a string value do not count, since a
    quoted snippet is not a block boundary) combined with the double-quoted
    tool marker and a brace opener.
    """
    tool_marker = '"tool"'
    brace = "{"
    fence = "`" * 3
    if tool_marker not in text or brace not in text or fence not in text:
        return []
    positions = _fence_positions(text)
    if len(positions) % 2 != 1:
        return []
    seg = text[positions[-1]:]
    if seg.endswith(fence):
        # The closing fence of the block is structure, not part of the value:
        # leaving it in would append it to the last string argument.
        seg = seg[:-len(fence)]
    if tool_marker in seg and brace in seg:
        return [seg]
    return []


#: Opening tag of the ``<json>{...}</json>`` call wrapper, with the optional
#: reserved marker a model may put in front of the element name.
_JSON_WRAPPER_OPEN_RE = re.compile(
    r"<[\s\u2502\uFF5C|:]*json[\s\u2502\uFF5C|:]*>",
    re.IGNORECASE,
)


def _json_wrapper_bodies(text: str) -> List[str]:
    """Return the bodies of the ``<json>{...}</json>`` call wrappers.

    The wrapper is a dialect of its own: it carries the whole call and no
    parameter tags, so the fenced-block scanners never see it. Diagnostics
    have to read the bodies directly, otherwise a broken wrapper is reported
    as ordinary prose and the model is never asked to fix it.
    """
    bodies: List[str] = []
    for match in _JSON_WRAPPER_OPEN_RE.finditer(text or ""):
        rest = text[match.end():]
        stop = re.search(r"<\s*/", rest)
        limit = match.end() + (stop.start() if stop else len(rest))
        bodies.append(text[match.end():limit])
    return bodies


def _wrapper_body_is_call(obj: Any) -> bool:
    """Return True when *obj* carries a tool call in either wrapper shape."""
    if not isinstance(obj, dict):
        return False
    if _normalize_call(obj) is not None:
        return True
    if len(obj) == 1:
        tool, value = next(iter(obj.items()))
        return (isinstance(value, dict)
                and re.match(r"^[A-Za-z_][A-Za-z0-9_]*$", str(tool)) is not None)
    return False


def _wrapper_body_unparsed(body: str) -> bool:
    """Return True when a wrapper body holds a call that cannot be recovered.

    A body that parses as-is, or that parses after closing its unbalanced
    braces, is NOT reported: the parser has already recovered that call, and
    a second complaint about it would tell the model to fix a solved problem.
    """
    if '"tool"' not in body and "{" not in body:
        return False
    obj = _json_loads_lenient(body.strip())
    if _wrapper_body_is_call(obj):
        return False
    fixed = _repair_unclosed_braces(body.strip())
    if fixed is not None and _wrapper_body_is_call(_json_loads_lenient(fixed)):
        return False
    return True


def _unparsed_tool_json_blocks(text: str) -> int:
    """Count fenced JSON blocks that look like tool calls but cannot be
    parsed even with the lenient repair, or truncated before the closing
    fence. Used to stop silent spins when the model emits malformed tool-call
    JSON."""
    count = 0
    for block in split_fenced_blocks(text):
        if '"tool"' not in block or "{" not in block:
            continue
        objs = _extract_balanced_json_objects(block)
        if objs and not any(_json_loads_lenient(o) is not None for o in objs):
            count += 1
    # A call written in the <json> wrapper never reaches the fenced scan
    # above: without this branch the loop reads a broken wrapper as ordinary
    # prose and the model is never asked to fix it.
    count += sum(1 for body in _json_wrapper_bodies(text)
                 if _wrapper_body_unparsed(body))
    trunc = _truncated_tool_json_segments(text)
    if trunc:
        # A cut-off tail is a single failure; count it and stop, otherwise
        # the unbalanced-tail branch below would double-count it.
        return count + len(trunc)
    if "```" in text and '"tool"' in text and "{" in text:
        if not _extract_balanced_json_objects(text):
            count += 1
    return count


def _json_parse_cause(raw: str) -> str:
    """Return a human-readable reason why *raw* is not valid JSON.

    When the plain parse fails, the lenient repair is also attempted so the
    cause reflects the state after repair (the most actionable diagnosis).
    """
    first_cause = ""
    try:
        json.loads(raw)
        return ""
    except Exception as e:
        first_cause = f"{type(e).__name__}: {e}"
    repaired = _escape_raw_newlines_in_strings(raw)
    if repaired != raw:
        try:
            json.loads(repaired)
            return ("repaired by escaping raw newlines in string values "
                    f"(original error: {first_cause})")
        except Exception as e:
            return f"{first_cause}; after newline repair: {type(e).__name__}: {e}"
    return first_cause


def _unparsed_tool_json_diagnostics(text: str) -> List[Dict[str, str]]:
    """Return per-block diagnostics for tool-call JSON that did not parse.

    Each entry: {"snippet": first 220 chars of the failing block/object,
    "cause": parse-failure reason}. This gives the model actionable details
    (the exact JSONDecodeError position/message) instead of the generic
    "could not be parsed" text, so it can decide between fixing one field
    and switching tools. Called both when NO block parsed and when only
    PART of a batch parsed - the failed blocks are then reported next to
    the successful calls they were batched with.
    """
    diagnostics: List[Dict[str, str]] = []
    blocks = split_fenced_blocks(text)
    # Batches are allowed: every fenced block is validated on its own and the
    # per-block diagnostics below name exactly WHICH blocks failed to parse,
    # whether the message was a single call or a (partially parsed) batch.
    tool_blocks = [b for b in blocks if '"tool"' in b and "{" in b]
    # The <json> wrapper carries its call without any fence, so a broken one
    # is invisible to the scanners above; its body is diagnosed as a block.
    tool_blocks.extend(body for body in _json_wrapper_bodies(text)
                       if _wrapper_body_unparsed(body))
    for seg in _truncated_tool_json_segments(text):
        seg_details = _unbalanced_json_details(seg)
        diagnostics.append({
            "snippet": seg[:220],
            "cause": (f"the fenced JSON block is TRUNCATED (no closing fence before "
                      f"the end of the message); {_unclosed_summary(seg_details)} - "
                      "re-emit the complete call")
        })
    for block in tool_blocks:
        objs = _extract_balanced_json_objects(block)
        if not objs:
            block_details = _unbalanced_json_details(block)
            diagnostics.append({
                "snippet": block[:220],
                "cause": ("no balanced JSON object found in the fenced block: "
                          + _unclosed_summary(block_details)),
            })
            continue
        for obj in objs:
            if _json_loads_lenient(obj) is not None:
                continue
            cause = _json_parse_cause(obj) or "unknown parse failure"
            diagnostics.append({"snippet": obj[:220], "cause": cause})
    return diagnostics


def _unparsed_block_signature(diagnostics: List[Dict[str, str]]) -> str:
    """Fingerprint the diagnostics list so IDENTICAL repeats can be caught.

    Two malformed blocks that produce the same snippet set are considered
    the same mistake; the parse-error branch uses the signature to warn the
    model instead of re-feeding the identical broken call.
    """
    if not diagnostics:
        return ""
    import hashlib
    h = hashlib.sha256()
    for d in diagnostics:
        h.update((d.get("snippet") or "").encode("utf-8", "replace"))
        h.update(b":")
    return h.hexdigest()[:40]


#: Arguments that belong to the platform, not to the model.
#:
#: The set is EMPTY on purpose. A model-supplied consent flag used to be
#: dropped here, before dispatch; the silent drop made a refused call look
#: like a successful one, and the model never learned why it could not
#: confirm its own operation. The flag now travels to the dispatcher, which
#: rejects it with a structured error (``unknown_args``) the model can act on.
_INTERNAL_ONLY_ARGS: Dict[str, set] = {}


def _normalize_call(obj: Any) -> Optional[Dict[str, Any]]:
    if not isinstance(obj, dict):
        return None
    name = obj.get("tool") or obj.get("name") or obj.get("tool_name")
    if not name or not isinstance(name, str):
        return None
    reserved = {"tool", "name", "tool_name", "args", "arguments", "parameters"}
    if isinstance(obj.get("args"), dict):
        args = obj["args"]
    elif isinstance(obj.get("arguments"), dict):
        args = obj["arguments"]
    elif isinstance(obj.get("parameters"), dict):
        args = obj["parameters"]
    else:
        args = {k: v for k, v in obj.items() if k not in reserved}
    if not isinstance(args, dict):
        args = {}
    # Consent is never part of a tool call. The model can emit this argument
    # (it is in the schema of some tools as an internal one); it is dropped
    # here so no parsing path - fenced JSON, repaired JSON or DSML - can turn
    # a model-generated field into a user approval.
    if name in _INTERNAL_ONLY_ARGS:
        args = dict(args)
        for internal in _INTERNAL_ONLY_ARGS[name]:
            args.pop(internal, None)
    return {"tool": name, "args": args}

# SPDX-FileCopyrightText: 2026 SagaAI Platform, Deinekin T.V.
# SPDX-License-Identifier: PolyForm-Noncommercial-1.0.0
