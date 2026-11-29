# -*- coding: utf-8 -*-
"""The head of the system prompt must not change between two steps.

A provider prefix cache reuses only a byte-identical head of the request. The
prompt is one message assembled from a dozen blocks, so a single volatile line
early in that message rewrites the prefix on every step and nothing is ever
reused. The volatile facts therefore belong at the tail, and the size line of
the memory block carries no revision or timestamp.
"""

# SPDX-FileCopyrightText: 2026 SagaAI Platform, Deinekin T.V.
# SPDX-License-Identifier: PolyForm-Noncommercial-1.0.0

import re

import core.paths
from core import orchestrators as orch
from core import personal_memory as pm


def _stable_head(text, length=2000):
    """Return the first *length* characters of an assembled prompt."""
    return text[:length]


def _assemble(tmp_path, monkeypatch):
    """Build the prompt of one employee with an isolated memory folder."""
    monkeypatch.setattr(core.paths, "DATA_DIR", str(tmp_path))
    pm.write_memory("orchestrator:marketer", "## Notes\n- первая заметка")
    return orch._extend_prompt_with_memory("BASE PROMPT", "marketer")


def test_memory_size_line_has_no_revision_or_timestamp(tmp_path, monkeypatch):
    """Revision and write time change on every note; the prompt must not."""
    prompt = _assemble(tmp_path, monkeypatch)
    block = prompt.split("## Memory", 1)[1]
    assert "revision" not in block.lower()
    assert not re.search(r"\d{4}-\d{2}-\d{2}T\d{2}", block)


def test_memory_block_points_to_the_tool_instead_of_reporting_state(tmp_path, monkeypatch):
    """Live state is one call away and must not be inlined into the prompt."""
    prompt = _assemble(tmp_path, monkeypatch)
    assert "get_personal_memory" in prompt
    assert not re.search(r"holds \d+ of \d+ bytes", prompt)


def test_two_builds_share_the_same_head(tmp_path, monkeypatch):
    """A second build after another note keeps the prompt head byte-identical."""
    first = _assemble(tmp_path, monkeypatch)
    pm.write_memory("orchestrator:marketer", "## Notes\n- ещё одна заметка")
    second = orch._extend_prompt_with_memory("BASE PROMPT", "marketer")
    assert _stable_head(first) == _stable_head(second)


def test_volatile_facts_sit_at_the_tail_of_the_prompt():
    """The date block is the last one and the sandbox block follows the tools."""
    source = (
        __import__("pathlib").Path(__file__).resolve().parent.parent
        / "core" / "orchestrator_prompt.py"
    ).read_text(encoding="utf-8")
    body = source.split("def build_assistant_dicts_impl", 1)[1]
    order = [
        body.index("_extend_prompt_with_memory("),
        body.index("_extend_prompt_with_tools("),
        body.index("_extend_prompt_with_sandbox("),
        body.index("_extend_prompt_with_current_date("),
    ]
    assert order == sorted(order), order


def test_rag_status_block_is_not_in_the_prompt_head():
    """A base whose status flips rewrites the head if the block sits there."""
    source = (
        __import__("pathlib").Path(__file__).resolve().parent.parent
        / "core" / "orchestrator_prompt.py"
    ).read_text(encoding="utf-8")
    body = source.split("def build_assistant_dicts_impl", 1)[1]
    assert body.index("_extend_prompt_with_connections(") < body.index(
        "_extend_prompt_with_rag_bases(")
