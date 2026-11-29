# -*- coding: utf-8 -*-
"""tests/test_tool_array_payload_display.py - empty-bracket residue in the chat.

The model emits a tool call as a JSON ARRAY inside a fenced block:

    ```json
    [
      {"tool": "current_workspace", "args": {}}
    ]
    ```

Display cleanup removes the balanced ``{...}`` object but used to leave the
surrounding ``[`` and ``]`` behind, so the chat showed a bare empty array
instead of either the prose or nothing at all. These tests pin the whole
payload to nothing and keep real code inside fences untouched.
"""
import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from tests._st_mock import install_streamlit_mock  # noqa: E402


@pytest.fixture()
def strip():
    """Return ``_strip_tool_calls`` under the streamlit mock."""
    with install_streamlit_mock():
        from ui.pages.orchestrator_text import _strip_tool_calls
        yield _strip_tool_calls


def _array_payload(*calls):
    """Return one fenced JSON array carrying the given tool calls."""
    body = ",\n".join(
        '  {\n    "tool": "' + tool + '",\n    "args": ' + args + "\n  }"
        for tool, args in calls
    )
    return "```json\n[\n" + body + "\n]\n```"


def test_array_payload_renders_nothing(strip):
    """Given a block that is only an array of calls, then nothing is shown."""
    text = _array_payload(("current_workspace", "{}"))

    assert strip(text) == ""


def test_array_payload_keeps_prose_around_it(strip):
    """Given prose plus an array of calls, then only the prose survives."""
    text = "Проверяю папку.\n\n" + _array_payload(("list_files", '{"max_depth": 2}'))

    assert strip(text) == "Проверяю папку."


def test_array_of_two_calls_leaves_no_brackets(strip):
    """Given two calls in one array, then no bracket residue is rendered."""
    text = _array_payload(
        ("read_file", '{"path": "a.py"}'),
        ("verify_file", '{"path": "a.py"}'),
    )

    cleaned = strip(text)

    assert cleaned == ""


def test_bare_empty_array_on_its_own_line_is_removed(strip):
    """Given a leftover empty array line, then it is not rendered."""
    text = "Продолжаю.\n[\n]\nГотово."

    assert strip(text) == "Продолжаю.\n\nГотово."


def test_empty_brackets_inside_prose_are_kept(strip):
    """Guard: empty brackets that belong to a sentence stay in the sentence."""
    text = "Список [] пуст, элементов нет."

    assert strip(text) == text


def test_code_inside_a_fence_survives(strip):
    """Guard: a fenced code block is not a tool payload and must be shown."""
    text = "Пример:\n\n```python\nrows = []\nif not rows:\n    print(rows[0])\n```"

    cleaned = strip(text)

    assert "rows = []" in cleaned
    assert "print(rows[0])" in cleaned


def test_array_payload_marks_message_as_having_calls():
    """Given an array payload, then the message is flagged as a tool-call one."""
    with install_streamlit_mock():
        from ui.pages.orchestrator_text import _strip_tool_calls_for_message

        display, has_calls = _strip_tool_calls_for_message(
            _array_payload(("current_workspace", "{}"))
        )

    assert display == ""
    assert has_calls is True

# SPDX-FileCopyrightText: 2026 SagaAI Platform, Deinekin T.V.
# SPDX-License-Identifier: PolyForm-Noncommercial-1.0.0
