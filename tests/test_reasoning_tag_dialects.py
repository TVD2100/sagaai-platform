# -*- coding: utf-8 -*-
"""Chain-of-thought arrives under more tag names than the first three.

A thinking model marks its internal reasoning with a tag of its own choosing.
The stripper knew ``think``, ``thinking`` and ``thought``, so a model that
wrote ``<analysis>`` or ``<reflection>`` had its private reasoning rendered in
chat and stored in the history, where the next step pays for it again and the
model reads its own notes back as if they were dialogue.
"""

# SPDX-FileCopyrightText: 2026 SagaAI Platform, Deinekin T.V.
# SPDX-License-Identifier: PolyForm-Noncommercial-1.0.0

import pytest

from core.api_reasoning import strip_reasoning

CLOSED = [
    ("analysis", "<analysis>secret</analysis>Answer"),
    ("reflection", "<reflection>secret</reflection>Answer"),
    ("reasoning", "<reasoning>secret</reasoning>Answer"),
    ("thinking", "<thinking>secret</thinking>Answer"),
    ("thought", "<thought>secret</thought>Answer"),
    ("think", "<think>secret</think>Answer"),
]


@pytest.mark.parametrize("name,text", CLOSED)
def test_closed_block_of_every_dialect_is_removed(name, text):
    out = strip_reasoning(text)
    assert "secret" not in out, name
    assert out.strip() == "Answer"


@pytest.mark.parametrize("name", ["analysis", "reflection"])
def test_unclosed_block_keeps_the_payload_after_it(name):
    text = "<" + name + ">secret\n```json\n{\"tool\": \"x\"}\n```"
    out = strip_reasoning(text)
    assert "secret" not in out
    assert "```json" in out


@pytest.mark.parametrize("name", ["analysis", "reflection"])
def test_unclosed_block_without_payload_leaves_clean_prose(name):
    text = "Готово.\n<" + name + ">secret and unfinished"
    out = strip_reasoning(text)
    assert out.strip() == "Готово."


def test_a_word_merely_containing_a_tag_name_is_kept():
    """A prose word must not be mistaken for a reasoning tag."""
    text = "Рефлексия и анализ - часть отчёта, а не разметка."
    assert strip_reasoning(text) == text


def test_uppercase_dialect_is_removed_too():
    out = strip_reasoning("<ANALYSIS>secret</ANALYSIS>Answer")
    assert "secret" not in out
    assert out.strip() == "Answer"
