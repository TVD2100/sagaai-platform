# -*- coding: utf-8 -*-
"""tests/test_delegation_markup_routing.py - tree tools reached through markup.

The loop executes the tools that touch the run tree (``spawn_agent``,
``subagent_status`` and their siblings) in their own phase, BEFORE the plain
dispatch of the batch: starting a child inside ``dispatch`` would wait for the
workspace-binding lock the parent holds for the whole step. The dispatcher
refuses those names outright for exactly that reason.

A model that writes the call in one of the fallback markup dialects instead of
the fenced-JSON contract must therefore still reach that phase - otherwise a
legitimate delegation is answered with a refusal the model cannot act on, and
the step is lost.

The second half of the rule matters just as much: a markup call whose arguments
are INCOMPLETE must not be run with empty arguments. It stays in the ordinary
path and is refused there with the format guidance, so the model learns what to
fix instead of silently starting a child without a brief.
"""
from __future__ import annotations

import json
import os
import sys

sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))

from dev_agent.loop.state import AgentLoopState  # noqa: E402
from dev_agent.loop.steps import executing  # noqa: E402
from dev_agent.loop.steps.runtime import LoopRuntime  # noqa: E402


class RecordingDispatcher:
    """Dispatcher surface that records every call it is asked to run."""

    def __init__(self) -> None:
        self.dispatched = []

    def dispatch_json(self, call):
        self.dispatched.append(call)
        return {"ok": True, "tool": call.get("tool", "")}

    def dispatch(self, tool, args=None):
        self.dispatched.append({"tool": tool, "args": args or {}})
        return {"ok": True, "tool": tool}


def _state(calls):
    state = AgentLoopState(task="test", thread_id="thread-1", run_id="run-1")
    state.phase = "executing"
    state.parsed_calls = calls
    return state


def _spawn_args():
    return {"agent_slug": "dev_agent",
            "request": {"goal": "survey the domain", "brief": "read only"}}


def _capture_fanout(monkeypatch):
    """Replace the fan-out with a recorder; return the list it fills."""
    seen = []

    def _fake(calls, **_kwargs):
        for call in calls:
            seen.append(call)
        return [{"ok": True, "tool": call.get("tool", "")} for call in calls]

    monkeypatch.setattr(executing, "execute_delegation_calls", _fake)
    return seen


# ─── the fan-out takes a complete markup call ──────────────────────────────


def test_markup_delegation_call_reaches_the_fanout(monkeypatch):
    """A complete ``spawn_agent`` written as markup starts the child."""
    seen = _capture_fanout(monkeypatch)
    state = _state([{"tool": "spawn_agent", "args": _spawn_args(), "_dsml": True}])

    results = executing._run_delegation(state, LoopRuntime(dispatcher=RecordingDispatcher()))

    assert [call["tool"] for call in seen] == ["spawn_agent"]
    assert results[0]["ok"] is True


def test_json_delegation_call_still_reaches_the_fanout(monkeypatch):
    """The fenced-JSON route is unchanged by the markup rule."""
    seen = _capture_fanout(monkeypatch)
    state = _state([{"tool": "spawn_agent", "args": _spawn_args()}])

    executing._run_delegation(state, LoopRuntime(dispatcher=RecordingDispatcher()))

    assert [call["tool"] for call in seen] == ["spawn_agent"]


def test_markup_status_call_reaches_the_fanout(monkeypatch):
    """Every tree tool takes the same route, not only the launching one."""
    seen = _capture_fanout(monkeypatch)
    state = _state([{"tool": "subagent_status", "args": {"run_id": "r1"}, "_dsml": True}])

    executing._run_delegation(state, LoopRuntime(dispatcher=RecordingDispatcher()))

    assert [call["tool"] for call in seen] == ["subagent_status"]


# ─── an incomplete markup call keeps the ordinary path ─────────────────────


def test_incomplete_markup_delegation_call_is_not_run(monkeypatch):
    """A markup call with no arguments is refused, never dispatched empty."""
    seen = _capture_fanout(monkeypatch)
    state = _state([{"tool": "spawn_agent", "args": {}, "_dsml": True}])

    results = executing._run_delegation(state, LoopRuntime(dispatcher=RecordingDispatcher()))

    assert seen == []
    assert results == {}


def test_incomplete_markup_call_is_refused_with_guidance(monkeypatch):
    """The model is told what is wrong instead of being left with a dead end."""
    _capture_fanout(monkeypatch)
    dispatcher = RecordingDispatcher()
    state = _state([{"tool": "spawn_agent", "args": {}, "_dsml": True}])

    executing.execute_step(state, LoopRuntime(dispatcher=dispatcher))

    assert dispatcher.dispatched == [], dispatcher.dispatched
    payload = json.loads(state.user_message.splitlines()[0])["tool_result"]
    assert payload.get("markup_invalid") is True
    assert "spawn_agent" in payload.get("error", "")
