# -*- coding: utf-8 -*-
"""The system prompts describe ONE tool-call format: a fenced JSON block.

A model reads the prompt as the complete contract, so any mention of a second
dialect is an invitation to write it - and a model trained on that dialect
follows the example instead of the rule. The prompts therefore never name it,
never show its syntax and never call it a fallback; the parser keeps accepting
it silently for the models that emit it anyway.

The rule covers every surface a model reads: both shipped system prompts and
the generated ``## Available tools`` catalog block.
"""

# SPDX-FileCopyrightText: 2026 SagaAI Platform, Deinekin T.V.
# SPDX-License-Identifier: PolyForm-Noncommercial-1.0.0

import re
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parent.parent

#: Every spelling the removed dialect appeared under in the prompts.
_FORBIDDEN = re.compile(r"dsml|fallback dialect|reserved-token", re.IGNORECASE)

PROMPT_PATHS = [
    "dev_agent/system_prompt.md",
    "defaults/orchestrators/ya_agent/system_prompt.md",
]


@pytest.mark.parametrize("rel_path", PROMPT_PATHS)
def test_prompt_never_names_a_second_format(rel_path):
    """No shipped prompt mentions the tolerated dialect at all."""
    text = (ROOT / rel_path).read_text(encoding="utf-8")
    found = sorted({m.group(0) for m in _FORBIDDEN.finditer(text)})
    assert found == [], f"{rel_path} still names the dialect: {found}"


@pytest.mark.parametrize("rel_path", PROMPT_PATHS)
def test_prompt_states_the_fenced_json_contract(rel_path):
    """The single format is still spelled out, not merely left unopposed."""
    text = (ROOT / rel_path).read_text(encoding="utf-8")
    assert "```json" in text
    assert re.search(r"fenced[ -]JSON|фенс-JSON", text, re.IGNORECASE)


def test_devagent_prompt_does_not_show_angle_bracket_tool_calls():
    """The prompt no longer teaches the dialect by showing its syntax."""
    text = (ROOT / "dev_agent/system_prompt.md").read_text(encoding="utf-8")
    # The reserved-token spelling used U+FF5C fullwidth vertical bars.
    assert "\uff5c" not in text


def test_available_tools_block_asks_for_json_only():
    """The generated catalog block must not offer a second format either."""
    from core.orchestrator_tools import render_available_tools_block

    block = render_available_tools_block("dev_agent")
    assert block, "the catalog block must render"
    found = sorted({m.group(0) for m in _FORBIDDEN.finditer(block)})
    assert found == [], f"the tools block names the dialect: {found}"
    assert "fenced JSON" in block


def test_ya_agent_prompt_does_not_enumerate_legacy_wrappers():
    """The wrapper list taught the model which tags to write."""
    text = (ROOT / "defaults/orchestrators/ya_agent/system_prompt.md").read_text(
        encoding="utf-8")
    for tag in ("<invoke>", "<tool_call>", "<parameter>", "<question>"):
        assert tag not in text, f"the prompt still lists {tag}"
