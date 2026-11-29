# -*- coding: utf-8 -*-
"""The call format is restated at the tail of the prompt.

A model reads the catalog it just received as the nearest description of
what it may do, and models trained on a chat-template dialect follow the
nearest text instead of a rule stated far above. The format therefore
appears twice: as the rule in the body and again right after the tool
catalog, before the volatile date block that must stay at the tail.
"""

# SPDX-FileCopyrightText: 2026 SagaAI Platform, Deinekin T.V.
# SPDX-License-Identifier: PolyForm-Noncommercial-1.0.0

import re
from pathlib import Path

from core.orchestrator_prompt import _extend_prompt_with_tool_format_reminder_impl

ROOT = Path(__file__).resolve().parent.parent

_FORBIDDEN = re.compile(r"dsml|fallback dialect|reserved-token", re.IGNORECASE)


def _prompt_with_reminder(base="BASE PROMPT"):
    """Return *base* with the tail reminder appended."""
    return _extend_prompt_with_tool_format_reminder_impl(base)


def test_reminder_is_appended_to_a_prompt():
    """The helper returns the prompt plus the tail reminder."""
    prompt = _prompt_with_reminder()
    assert prompt.startswith("BASE PROMPT")
    assert len(prompt) > len("BASE PROMPT")


def test_reminder_states_the_fenced_json_contract():
    """The reminder names the one format and shows it."""
    prompt = _prompt_with_reminder()
    tail = prompt[len("BASE PROMPT"):]
    assert "```json" in tail
    assert re.search(r"fenced[ -]JSON", tail, re.IGNORECASE)


def test_reminder_never_names_a_second_dialect():
    """Naming a dialect invites it back, so the reminder names only one."""
    prompt = _prompt_with_reminder()
    found = sorted({m.group(0) for m in _FORBIDDEN.finditer(prompt)})
    assert found == [], found


def test_reminder_keeps_an_empty_prompt_empty():
    """An employee without a prompt body gets no orphan tail."""
    assert _extend_prompt_with_tool_format_reminder_impl("") == ""


def test_reminder_follows_the_tool_catalog_and_precedes_the_date():
    """The order in the assembly is what makes the reminder the last rule."""
    source = (ROOT / "core" / "orchestrator_prompt.py").read_text(encoding="utf-8")
    body = source.split("def build_assistant_dicts_impl", 1)[1]
    order = [
        body.index("_extend_prompt_with_tools("),
        body.index("_extend_prompt_with_tool_format_reminder_impl("),
        body.index("_extend_prompt_with_current_date("),
    ]
    assert order == sorted(order), order
