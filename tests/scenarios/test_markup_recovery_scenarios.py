# -*- coding: utf-8 -*-
"""tests/scenarios/test_markup_recovery_scenarios.py - user-level scenarios
for a call the model wrote with one structural mistake.

Scenario 1 - a ``<json>`` call without its outer closing brace still executes.
Scenario 2 - a question mark inside an argument does not hold the step.
Scenario 3 - an empty answer is retried and the task proceeds.
Scenario 4 - unrecoverable damage is reported, then the next call executes.
"""
from __future__ import annotations

import os
import sys

HERE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
PKG_ROOT = os.path.dirname(HERE)
if PKG_ROOT not in sys.path:
    sys.path.insert(0, PKG_ROOT)

from dev_agent.agent_loop import run_agent_loop  # noqa: E402

_DONE = '```json\n{"loop_status": "awaiting_user"}\n```'


def _make_skill():
    return {"text": "system prompt", "service": "mock",
            "model": "mock-model", "temperature": 0.1}


def _scripted_send(responses):
    box = {"it": iter(responses)}

    def _send(*args, **kwargs):
        try:
            return next(box["it"])
        except StopIteration:
            return ""

    return _send


class RecordingDispatcher:
    def __init__(self):
        self.recorded = []

    def dispatch_json(self, call):
        self.recorded.append(call)
        return {"ok": True, "tool": call.get("tool", "")}

    def dispatch(self, tool, args=None):
        self.recorded.append({"tool": tool, "args": args or {}})
        return {"ok": True, "tool": tool, "applied": True}


def test_scenario_wrapper_call_with_missing_brace_executes(monkeypatch):
    """Given a wrapper call missing its outer closing brace, when the loop
    runs, then the tool executes with its real arguments."""
    import dev_agent.agent_loop as al

    broken = ('<json>{"tool": "read_file", "args": {"path": "README.md", '
              '"limit": 40}</json>')
    monkeypatch.setattr(al, "send_request", _scripted_send([broken, "Read.\n" + _DONE]))
    disp = RecordingDispatcher()

    result = run_agent_loop("read", _make_skill(), disp, auto_apply=True, max_steps=8)

    assert [c["args"] for c in disp.recorded] == [{"path": "README.md", "limit": 40}]
    assert result.status == "awaiting_user"


def test_scenario_question_inside_an_argument_does_not_stop_the_step(monkeypatch):
    """Given a call asking a question inside its argument, when the loop runs,
    then the call executes and the step is not held for an approval."""
    import dev_agent.agent_loop as al

    message = ('<json>{"tool": "read_file", "args": {"path": "apps/chess/README.md", '
               '"note": "rules with no castling? or not"}}</json>')
    monkeypatch.setattr(al, "send_request", _scripted_send([message, "Read.\n" + _DONE]))
    disp = RecordingDispatcher()

    result = run_agent_loop("survey", _make_skill(), disp, auto_apply=True, max_steps=8)

    assert [c["tool"] for c in disp.recorded] == ["read_file"], disp.recorded
    assert disp.recorded[0]["args"]["path"] == "apps/chess/README.md"
    assert result.status == "awaiting_user"


def test_scenario_empty_answer_is_retried_and_the_task_proceeds(monkeypatch):
    """Given an empty first answer, when the loop runs, then the model is asked
    again and the recovered answer executes the call."""
    import dev_agent.agent_loop as al

    call = '```json\n{"tool": "list_files", "args": {"subdir": "apps"}}\n```'
    monkeypatch.setattr(al, "send_request",
                        _scripted_send(["", call, "Listed.\n" + _DONE]))
    disp = RecordingDispatcher()

    result = run_agent_loop("list", _make_skill(), disp, auto_apply=True, max_steps=8)

    assert [c["args"] for c in disp.recorded] == [{"subdir": "apps"}]
    assert result.status == "awaiting_user"


def test_scenario_unrecoverable_call_is_reported_then_fixed(monkeypatch):
    """Given a wrapper whose string is never closed, when the loop runs, then
    nothing executes blindly, the model is told what is wrong, and its next
    message executes a correct call."""
    import dev_agent.agent_loop as al

    broken = '<json>{"tool": "read_file", "args": {"path": "a.py</json>'
    fixed = '```json\n{"tool": "read_file", "args": {"path": "a.py"}}\n```'
    monkeypatch.setattr(al, "send_request",
                        _scripted_send([broken, fixed, "Read.\n" + _DONE]))
    disp = RecordingDispatcher()

    result = run_agent_loop("read", _make_skill(), disp, auto_apply=True, max_steps=8)

    assert [c["args"] for c in disp.recorded] == [{"path": "a.py"}]
    joined = "\n".join(str(m.get("content", "")) for m in result.history)
    assert "could not be parsed" in joined

# SPDX-FileCopyrightText: 2026 SagaAI Platform, Deinekin T.V.
# SPDX-License-Identifier: PolyForm-Noncommercial-1.0.0
