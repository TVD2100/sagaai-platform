# -*- coding: utf-8 -*-
"""tests/test_dsml_param_tags.py - argument extraction from tool-call markup.

Models emit tool calls in several markup dialects besides the fenced-JSON
contract, and they mix the dialects within one message. Four properties are
pinned here, because a model that follows any of them must still reach the
tool with complete arguments:

* the closing tag of a parameter may carry the ``tool`` prefix the model used
  in its opening tag (``<parameter>...</toolparameter>``);
* the opening tag itself may carry that prefix in the AI Studio dialect
  (``<toolparameter>...</toolparameter>``);
* a parameter declared ``string="false"`` whose text is a JSON object arrives
  as a dictionary, not as the raw text - a structured argument such as
  ``request`` is a contract object, and a string is refused downstream;
* numbers and booleans keep their native types.

The last case guards the existing behaviour against a regression from the
first three.
"""
from __future__ import annotations

import os
import sys

sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))

from dev_agent.loop.parse import _coerce_dsml_param, _extract_dsml_calls  # noqa: E402


def _call(open_tag: str, close_tag: str, name: str, value: str,
          attrs: str = 'string="true"') -> list:
    """Parse one single-parameter call written with the given tag pair."""
    text = (
        '<invoke name="set_workspace">'
        f'<{open_tag} name="{name}" {attrs}>{value}</{close_tag}>'
        '</invoke>'
    )
    return _extract_dsml_calls(text)


# ─── tag spelling ──────────────────────────────────────────────────────────


def test_closing_tag_with_tool_prefix_keeps_the_arguments():
    """An opening ``<parameter>`` closed by ``</toolparameter>`` is one tag pair.

    The model picks the prefix from either dialect for each half independently,
    so the closing half must be recognised by the same rule as the opening one.
    """
    calls = _call("parameter", "toolparameter", "path", "/tmp/apps/chess")

    assert len(calls) == 1
    assert calls[0]["args"] == {"path": "/tmp/apps/chess"}


def test_opening_tag_with_tool_prefix_keeps_the_arguments():
    """The AI Studio dialect spells both halves ``toolparameter``."""
    calls = _call("toolparameter", "toolparameter", "path", "/tmp/apps/chess")

    assert len(calls) == 1
    assert calls[0]["args"] == {"path": "/tmp/apps/chess"}


def test_opening_tool_prefix_with_plain_closing_keeps_the_arguments():
    """The prefix on the opening half alone is enough to name the parameter."""
    calls = _call("toolparameter", "parameter", "path", "/tmp/apps/chess")

    assert len(calls) == 1
    assert calls[0]["args"] == {"path": "/tmp/apps/chess"}


# ─── typed values ──────────────────────────────────────────────────────────


def test_json_object_argument_arrives_as_a_dictionary():
    """A structured argument declared ``string="false"`` is a JSON object.

    The model wraps a contract object (``request`` of ``spawn_agent``) in one
    parameter and types it as non-string. Returning the raw text hands the tool
    a string where its contract expects a mapping, so the call is refused even
    though the model sent every field.
    """
    value = _coerce_dsml_param('{"goal": "survey", "brief": "read only"}',
                               'name="request" string="false"')

    assert isinstance(value, dict), value
    assert value == {"goal": "survey", "brief": "read only"}


def test_json_array_argument_arrives_as_a_list():
    """The same rule covers an array-valued structured argument."""
    value = _coerce_dsml_param('["a.py", "b.py"]',
                               'name="artifacts" string="false"')

    assert value == ["a.py", "b.py"]


def test_plain_text_typed_as_non_string_stays_text():
    """Only JSON syntax is decoded; an ordinary word is not an object."""
    assert _coerce_dsml_param("dev_agent", 'name="slug" string="false"') == "dev_agent"


def test_numeric_and_boolean_values_keep_their_types():
    """The existing type coercion is unchanged by the structured values."""
    assert _coerce_dsml_param("30", 'name="limit" string="false"') == 30
    assert _coerce_dsml_param("true", 'name="flag" string="false"') is True
    assert _coerce_dsml_param("2.5", 'name="ratio" string="false"') == 2.5
