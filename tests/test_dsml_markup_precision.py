# -*- coding: utf-8 -*-
"""tests/test_dsml_markup_precision.py - exact boundaries of tool-call markup.

A model that writes a tool call as markup instead of fenced JSON routinely
puts markup INSIDE its values: a `content` argument that documents tool
calls, HTML that carries tags, code that prints a call, an example of the
dialect. A parser that ends a parameter at the first closing tag it meets,
and a call at the first `</invoke>`, therefore cuts the value and invents a
call out of the text it did not consume.

Seven shapes are pinned here, each observed in a stored dialog:

* A - the argument object sits in the invoke BODY under an ``args={}``
      attribute and no parameter tag is written at all;
* B - a complete ``<invoke>`` pair sits INSIDE a parameter value;
* C - a ``</parameter>`` sits INSIDE a parameter value;
* D - the call is ``<tool_call><json>{...}</json></tool_call>``, with the
      argument object and no parameter tags;
* E - the same dialect names the tool as the single key of that object;
* F - an invoke without a ``name`` must not lend its parameters to a
      neighbouring call;
* G - a batch whose first value holds the TEXT of the second call.

The last section guards shapes that already parse, so a fix for the seven
cannot quietly regress them.
"""
from __future__ import annotations

import os
import sys

sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))

from dev_agent.loop.parse import parse_tool_calls  # noqa: E402

MARK = "\uff5c\uff5cDSML\uff5c\uff5c"


def _calls(text: str) -> list:
    """Return the calls of *text* through the public entry point."""
    return parse_tool_calls(text)


# ─── A: the object sits in the invoke body ─────────────────────────────────


def test_body_object_under_args_attribute_is_recovered():
    """Given an invoke that declares ``args={}`` and puts the whole argument
    object in its body, when the message is parsed, then the object becomes
    the argument mapping instead of an empty call.

    No parameter tag is written, so a scanner that only looks for parameters
    sees nothing and the call is refused for missing arguments.
    """
    text = (
        '<' + MARK + ' invoke name="read_file" args={}>'
        '{"path": "tests/test_ci_check.py", "limit": 45}'
        '</' + MARK + ' parameter>'
    )

    calls = _calls(text)

    assert [c["tool"] for c in calls] == ["read_file"]
    assert calls[0]["args"] == {"path": "tests/test_ci_check.py", "limit": 45}


# ─── B and C: markup inside a value ────────────────────────────────────────


def test_complete_invoke_inside_a_value_keeps_the_value():
    """Given a parameter value that contains a complete ``<invoke>`` pair,
    when the message is parsed, then the value arrives whole and no call is
    invented from the text inside it.

    A documentation argument legitimately shows how a tool call looks; the
    enclosing call must stay the only call in the result.
    """
    text = (
        '<' + MARK + ' invoke name="propose_file">'
        '<parameter name="path">docs/calls.html</parameter>'
        '<parameter name="content">example: <invoke name="example">body</invoke> end</parameter>'
        '</' + MARK + ' invoke>'
    )

    calls = _calls(text)

    assert [c["tool"] for c in calls] == ["propose_file"], calls
    args = calls[0]["args"]
    assert args["path"] == "docs/calls.html"
    assert args["content"] == 'example: <invoke name="example">body</invoke> end'


def test_parameter_close_inside_a_value_keeps_the_value():
    """Given a parameter value that contains a literal ``</parameter>``,
    when the message is parsed, then the value keeps the text after it.

    The closing tag that ends the parameter is the one that closes the
    structure, not the first one that appears in the text.
    """
    text = (
        '<' + MARK + ' invoke name="propose_file">'
        '<parameter name="path">a.txt</parameter>'
        '<parameter name="content">first</parameter>second</parameter>'
        '</' + MARK + ' invoke>'
    )

    calls = _calls(text)

    assert [c["tool"] for c in calls] == ["propose_file"], calls
    assert calls[0]["args"]["content"] == "first</parameter>second"


# ─── D and E: the <json> dialect ───────────────────────────────────────────


def test_json_dialect_without_parameter_tags_is_a_call():
    """Given ``<tool_call><json>{...}</json></tool_call>`` where the object
    holds one tool name as its key, when the message is parsed, then the
    call is recovered with its arguments.

    The dialect carries no ``invoke`` and no ``parameter`` tag at all, so a
    tag-driven scanner returns nothing and the step is lost.
    """
    text = '<tool_call>\n<json>{"current_workspace": {}}</json>\n</tool_call>'

    calls = _calls(text)

    assert [c["tool"] for c in calls] == ["current_workspace"], calls
    assert calls[0]["args"] == {}


def test_json_dialect_keeps_arguments_of_the_named_tool():
    """Given the same dialect with a non-empty argument mapping, when the
    message is parsed, then the mapping arrives as the call arguments."""
    text = '<tool_call>\n<json>{"read_file": {"path": "a.py"}}</json></tool_call>'

    calls = _calls(text)

    assert [c["tool"] for c in calls] == ["read_file"], calls
    assert calls[0]["args"] == {"path": "a.py"}


# ─── F and G: neighbours must not bleed into each other ────────────────────


def test_invoke_without_a_name_does_not_lend_its_parameters():
    """Given a nameless invoke before a named one, when the message is
    parsed, then only the named call is returned with only its own
    parameters.

    A nameless invoke cannot be executed; letting its ``path`` leak into the
    next call would run that call against an argument the model gave to a
    different tool.
    """
    text = (
        '<tool_call>'
        '<invoke><parameter name="path">stray.py</parameter></invoke>'
        '<invoke name="read_file"><parameter name="path">good.py</parameter></invoke>'
        '</tool_call>'
    )

    calls = _calls(text)

    assert [c["tool"] for c in calls] == ["read_file"], calls
    assert calls[0]["args"] == {"path": "good.py"}


def test_value_holding_the_text_of_the_next_call_keeps_two_calls():
    """Given a batch whose first value contains the text of the second call,
    when the message is parsed, then exactly two calls come back, each with
    its own arguments.

    A call boundary found by the first ``</invoke>`` splits the batch into a
    truncated value and a phantom call.
    """
    inner = 'print(\'<invoke name="read_file">\')'
    text = (
        '<' + MARK + ' invoke name="run_code">'
        '<parameter name="code">' + inner + '</parameter>'
        '</' + MARK + ' invoke>'
        '<' + MARK + ' invoke name="read_file">'
        '<parameter name="path">x.py</parameter>'
        '</' + MARK + ' invoke>'
    )

    calls = _calls(text)

    assert [c["tool"] for c in calls] == ["run_code", "read_file"], calls
    assert calls[0]["args"] == {"code": inner}
    assert calls[1]["args"] == {"path": "x.py"}


# ─── H and I: broken tag syntax seen in stored messages ───────────────────


def test_closing_invoke_tag_without_slash_still_ends_the_call():
    """Given a batch whose first call is closed by ``<invoke>`` with the
    slash dropped, when the message is parsed, then the call still ends
    there and the next call keeps its own arguments.

    A model routinely drops that slash; reading the tag as an opener sends
    both calls' parameters to the first one and drops the second call.
    """
    text = (
        '<' + MARK + ' invoke name="apply_patch">'
        '<parameter name="args" string="false">{"path": "a.md"}</parameter>'
        '<' + MARK + ' invoke>'
        '<' + MARK + ' invoke name="apply_patch">'
        '<parameter name="args" string="false">{"path": "b.md"}</parameter>'
        '</' + MARK + ' invoke>'
    )

    calls = _calls(text)

    assert [c["tool"] for c in calls] == ["apply_patch", "apply_patch"], calls
    assert [c["args"]["path"] for c in calls] == ["a.md", "b.md"]


def test_parameter_that_swallows_its_own_name_is_recovered():
    """Given a parameter whose opening tag runs into the value
    (``name="limit": 60</parameter>``), when the message is parsed, then the
    value is recovered for the call that carries the broken tag and the next
    call keeps only its own arguments.

    A tag attribute never contains ``<``, so such a run is a typo of the
    model - not a parameter boundary. Dropping the value loses an argument;
    reading the tag as structure sends it to the following call.
    """
    text = (
        '<' + MARK + ' invoke name="read_file">'
        '<parameter name="path" string="true">a.py</parameter>'
        '<' + MARK + ' parameter name="limit": 60</' + MARK + ' parameter>'
        '</' + MARK + ' invoke>'
        '<' + MARK + ' invoke name="search_in_files">'
        '<parameter name="pattern" string="true">needle</parameter>'
        '<parameter name="path" string="true">b.py</parameter>'
        '</' + MARK + ' invoke>'
    )

    calls = _calls(text)

    assert [c["tool"] for c in calls] == ["read_file", "search_in_files"], calls
    assert calls[0]["args"] == {"path": "a.py", "limit": "60"}
    assert calls[1]["args"] == {"pattern": "needle", "path": "b.py"}


# ─── guards: shapes that already parse ─────────────────────────────────────


def test_guard_marker_wrapper_still_unwraps():
    """The ``name="args"`` wrapper keeps working after the boundary change."""
    text = (
        '<' + MARK + ' invoke name="read_file">'
        '<' + MARK + ' parameter name="args" string="false">{"path": "a.py"}</' + MARK + ' parameter>'
        '</' + MARK + ' invoke>'
    )

    calls = _calls(text)

    assert len(calls) == 1
    assert calls[0]["args"] == {"path": "a.py"}


def test_guard_per_parameter_tags_still_parse():
    """Separate parameter tags keep their own values and types."""
    text = (
        '<tool_call>'
        '<invoke name="read_file">'
        '<parameter name="path" string="true">core/api_layer.py</parameter>'
        '<parameter name="offset" string="false">30</parameter>'
        '</invoke>'
        '</tool_call>'
    )

    calls = _calls(text)

    assert len(calls) == 1
    assert calls[0]["args"] == {"path": "core/api_layer.py", "offset": 30}


def test_guard_two_sequential_calls_keep_their_order():
    """A batch of two ordinary calls is returned in emission order."""
    text = (
        '<tool_call>'
        '<invoke name="read_file"><parameter name="path">a.py</parameter></invoke>'
        '<invoke name="read_file"><parameter name="path">b.py</parameter></invoke>'
        '</tool_call>'
    )

    calls = _calls(text)

    assert [c["args"]["path"] for c in calls] == ["a.py", "b.py"]


def test_guard_fenced_json_is_unaffected():
    """The primary JSON path wins and never reaches the markup scanner."""
    text = '```json\n{"tool": "read_file", "args": {"path": "a.py"}}\n```'

    calls = _calls(text)

    assert len(calls) == 1
    assert calls[0]["tool"] == "read_file"
    assert calls[0].get("_dsml") is None

# SPDX-FileCopyrightText: 2026 SagaAI Platform, Deinekin T.V.
# SPDX-License-Identifier: PolyForm-Noncommercial-1.0.0
