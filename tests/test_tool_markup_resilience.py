# -*- coding: utf-8 -*-
"""tests/test_tool_markup_resilience.py - a call the model wrote with one
structural mistake must still reach its tool.

Four shapes are pinned here, each taken from a stored dialog in which the
step ended as if the model had stopped on purpose:

* a ``<json>`` wrapper whose call is missing ONE closing brace - the outer
  object stays unclosed while an inner one balances, so the lenient scanner
  returns the inner object and the call is lost;
* the same damage as seen by the diagnostics - a count of zero tells the loop
  there is nothing to report, so the model is never asked to fix the call;
* a question mark inside an argument value, read as a question to the user -
  which ends the step at the approval gate with the call unexecuted;
* an empty answer taken as a deliberate stop, so the task never starts.

The guards keep the repaired forms from regressing: a complete wrapper, a
question asked outside the call, and an answer that already has text.
"""
from __future__ import annotations

import json

from dev_agent.agent_loop import AgentLoopState, step_agent_loop
from dev_agent.loop.parse import (
    _unparsed_tool_json_blocks,
    _unparsed_tool_json_diagnostics,
    parse_tool_calls,
)
from dev_agent.loop.signals import _prose_looks_like_question

# A call with the OUTER closing brace dropped: three objects are opened and
# two closed, so the outer one never balances while ``request`` does.
_MISSING_BRACE = (
    '<json>{"tool": "spawn_agent", "args": {"agent_slug": "dev_agent", '
    '"background": true, "request": {"goal": "survey the layout", '
    '"brief": "read-only"}}</json>'
)

# The same damage around a balanced INNER object: a scanner that decodes the
# first object it can would hand back ``win`` as if it were the call.
_INNER_OBJECT = (
    '<json>{"tool": "read_file", "args": {"path": "a.py", '
    '"win": {"start": 1, "end": 9}}</json>'
)

# Unrecoverable damage: the string is never closed, so no brace repair can
# save the call and the model has to be told what is wrong.
_UNTERMINATED = '<json>{"tool": "spawn_agent", "args": {"goal": "cut off</json>'

# A survey brief that asks a question and rules options out. Both the ``?``
# and the ``no`` before it live inside the argument value.
_QUESTION_IN_ARGS = (
    '<json>{"tool": "spawn_agent", "args": {"agent_slug": "dev_agent", '
    '"request": {"goal": "Survey the chess app: rules with no castling and no '
    'en-passant lifetime, and the exact file layout under apps/chess? Return '
    'a structured report.", "brief": "read-only"}}}'
)

# ─── one missing closing brace ──────────────────────────────────────────────


def test_missing_brace_in_json_wrapper_keeps_the_call():
    """Given a ``<json>`` call missing its outer closing brace, when the
    message is parsed, then the call arrives with its arguments instead of
    being dropped.

    One dropped brace cost two full steps: the wrapper body never balanced,
    no fenced-block scanner saw it, and the step ended with nothing done.
    """
    calls = parse_tool_calls(_MISSING_BRACE)

    assert [c["tool"] for c in calls] == ["spawn_agent"], calls
    assert calls[0]["args"]["agent_slug"] == "dev_agent"
    assert calls[0]["args"]["background"] is True
    assert calls[0]["args"]["request"] == {"goal": "survey the layout",
                                           "brief": "read-only"}


def test_missing_brace_does_not_promote_an_inner_object():
    """Given the same damage around a balanced inner object, when the message
    is parsed, then the call keeps the WHOLE argument mapping instead of the
    inner object alone.

    The inner object parses on its own, so a repair that keeps every brace it
    finds but does not close the outer one returns ``win`` as the call and
    loses ``path`` with it.
    """
    calls = parse_tool_calls(_INNER_OBJECT)

    assert [c["tool"] for c in calls] == ["read_file"], calls
    assert calls[0]["args"] == {"path": "a.py", "win": {"start": 1, "end": 9}}


def test_guard_complete_json_wrapper_is_unchanged():
    """A complete wrapper keeps its call and gains no repair marker."""
    text = '<json>{"tool": "read_file", "args": {"path": "a.py"}}</json>'

    calls = parse_tool_calls(text)

    assert [c["tool"] for c in calls] == ["read_file"], calls
    assert calls[0]["args"] == {"path": "a.py"}


# ─── diagnostics reach the wrapper dialect ──────────────────────────────────


def test_diagnostic_counts_a_broken_json_wrapper():
    """Given an unrecoverable call in a ``<json>`` wrapper, when the blocks
    are counted, then the count is non-zero so the loop reports the failure
    instead of reading the message as ordinary prose."""
    assert _unparsed_tool_json_blocks(_UNTERMINATED) >= 1


def test_diagnostic_names_the_unclosed_construct():
    """Given the same wrapper, when the diagnostics are built, then one entry
    names the damage instead of staying silent."""
    diags = _unparsed_tool_json_diagnostics(_UNTERMINATED)

    assert diags, "a broken <json> call must be diagnosed"
    joined = " | ".join(d.get("cause", "") for d in diags).lower()
    assert "unterminated" in joined


def test_guard_valid_json_wrapper_is_not_diagnosed():
    """A wrapper whose call parses is neither counted nor diagnosed."""
    text = '<json>{"tool": "read_file", "args": {"path": "a.py"}}</json>'

    assert _unparsed_tool_json_blocks(text) == 0
    assert _unparsed_tool_json_diagnostics(text) == []


# ─── a question mark inside an argument is payload ──────────────────────────


def test_question_mark_inside_a_call_argument_is_not_a_question():
    """Given a call whose instruction asks a question and rules options out,
    when the prose is read, then no question to the user is found.

    Read as prose, the ``?`` and the ``no`` in that brief end the step at the
    approval gate and the call is never executed.
    """
    assert _prose_looks_like_question(_QUESTION_IN_ARGS) is False


def test_guard_question_outside_the_call_is_still_a_question():
    """A question in the prose beside a call is still a question."""
    text = ('Approve? (write "ok" and I start) '
            + '<json>{"tool": "read_file", "args": {"path": "a.py"}}</json>')

    assert _prose_looks_like_question(text) is True


# ─── an empty answer is not a deliberate stop ───────────────────────────────

_DONE = json.dumps({"loop_status": "awaiting_user"})


class _FakeCore:
    """Minimal dispatcher core used by step_agent_loop."""

    def __init__(self):
        self._in_agent_loop = False

    def set_history(self, *a, **k):
        pass

    def set_send_request(self, *a, **k):
        pass


class _FakeDispatcher:
    """Dispatcher whose only active path is the LLM call."""

    def __init__(self):
        self.core = _FakeCore()

    def dispatch(self, tool, args):
        return {"ok": True, "tool": tool, "args": args}

    def dispatch_json(self, call):
        return {"ok": True, "tool": call.get("tool", "")}


def _run_to_terminal(monkeypatch, responses):
    """Run one dialog step to its terminal phase; return (state, calls, events)."""
    import dev_agent.agent_loop as loop

    calls = []

    def send(user_message, assistant, **kwargs):
        calls.append(dict(assistant))
        return responses[min(len(calls) - 1, len(responses) - 1)]

    monkeypatch.setattr(loop, "send_request", send)
    state = AgentLoopState(task="t", auto_apply=False)
    state.phase = "calling_llm"
    state.user_message = "t"
    events = []
    for _ in range(10):
        state = step_agent_loop(state, dispatcher=_FakeDispatcher(),
                                on_event=events.append)
        if state.phase in ("done", "error"):
            break
    return state, calls, events


def test_empty_answer_is_retried_before_the_step_ends(monkeypatch):
    """Given an empty answer, when the step runs, then the model is asked
    again and the recovered answer continues the task."""
    state, calls, events = _run_to_terminal(
        monkeypatch, ["", _DONE + "Ответ после повтора."])

    assert len(calls) == 2, "an empty answer must be retried once"
    assert "Ответ после повтора." in state.assistant_text
    retries = [e for e in events if e.get("type") == "empty_answer_retry"]
    assert len(retries) == 1


def test_empty_answer_retry_is_bounded(monkeypatch):
    """Given an empty answer that stays empty, when the step runs, then the
    retry happens once and the step ends instead of looping."""
    state, calls, _events = _run_to_terminal(monkeypatch, [""])

    assert len(calls) == 2
    assert state.phase == "done"


def test_guard_non_empty_answer_is_not_retried(monkeypatch):
    """A normal answer is used as is and never costs a second call."""
    state, calls, _events = _run_to_terminal(
        monkeypatch, [_DONE + "Обычный ответ."])

    assert len(calls) == 1
    assert "Обычный ответ." in state.assistant_text

# SPDX-FileCopyrightText: 2026 SagaAI Platform, Deinekin T.V.
# SPDX-License-Identifier: PolyForm-Noncommercial-1.0.0
