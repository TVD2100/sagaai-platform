# -*- coding: utf-8 -*-
"""tests/scenarios/test_delegation_markup_scenario.py - a child starts
from a call the model wrote as markup.

Scenario (given -> when -> then):

  Given a dialog where the model answers with a ``spawn_agent`` call written
  in markup instead of the fenced-JSON contract - including the mixed tag
  spelling (a plain opening tag closed by the prefixed one) and the
  structured ``request`` object that models actually emit,
  when the loop executes that step,
  then the child is launched with the goal and brief the model wrote, and the
  model is not answered with a refusal about the call format.

  Given the same dialect with the arguments missing entirely,
  when the loop executes the step,
  then nothing is launched and the model is told which parameters are
  missing, so it can re-issue the call.

Both scenarios walk the loop through its public entry point - the same path a
dialog takes - rather than calling the phase helpers directly.
"""
from __future__ import annotations

import os
import sys

HERE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
PKG_ROOT = os.path.dirname(HERE)
if PKG_ROOT not in sys.path:
    sys.path.insert(0, PKG_ROOT)

import dev_agent.agent_loop as al  # noqa: E402
import dev_agent.loop.steps.executing as executing  # noqa: E402

MARK = "\uff5c\uff5cDSML\uff5c\uff5c"


def _mixed_dialect_spawn(goal: str, brief: str) -> str:
    """Return the call exactly as it arrived from the failing dialog.

    The opening tag is the plain one, the closing tag carries the ``tool``
    prefix of the other dialect, and the request object is one JSON parameter.
    """
    request = '{"goal": "' + goal + '", "brief": "' + brief + '"}'
    return (
        f'<{MARK} calls>\n'
        f'<{MARK} invoke name="spawn_agent">\n'
        f'<{MARK} parameter name="request" string="false">{request}' + chr(60) + f'/{MARK} toolparameter>\n'
        f'<{MARK} parameter name="background" string="false">true' + chr(60) + f'/{MARK} parameter>\n'
        f'<{MARK} parameter name="agent_slug" string="true">dev_agent' + chr(60) + f'/{MARK} parameter>\n'
        f'</{MARK} invoke>\n'
        f'</{MARK} calls>\n'
    )


def _make_skill() -> dict:
    return {"text": "system prompt", "service": "mock",
            "model": "mock-model", "temperature": 0.1}


def _scripted_send(responses: list):
    state = {"it": iter(responses)}

    def _send(*args, **kwargs):
        try:
            return next(state["it"])
        except StopIteration:
            return ""

    return _send


class RecordingDispatcher:
    """Dispatcher that records calls and refuses tree tools like the real one."""

    def __init__(self) -> None:
        self.dispatched = []

    def dispatch_json(self, call):
        self.dispatched.append(call)
        return {"ok": True, "tool": call.get("tool", "")}

    def dispatch(self, tool, args=None):
        self.dispatched.append({"tool": tool, "args": args or {}})
        return {"ok": True, "tool": tool, "applied": True}


def _capture_launches(monkeypatch) -> list:
    """Record the calls the fan-out receives instead of starting a child."""
    launched = []

    def _fake(calls, **_kwargs):
        for call in calls:
            launched.append(call)
        return [{"ok": True, "tool": call.get("tool", ""), "run_id": "child-1"}
                for call in calls]

    monkeypatch.setattr(executing, "execute_delegation_calls", _fake)
    return launched


def test_scenario_markup_spawn_starts_the_child(monkeypatch):
    """Given a spawn call in mixed markup, when the step runs, then the child
    starts with the goal the model wrote and no format refusal comes back."""
    launched = _capture_launches(monkeypatch)
    message = _mixed_dialect_spawn(
        goal="survey the chess domain",
        brief="read-only research, return a report",
    )
    responses = [
        message,
        "Child is running.\n```json\n{\"loop_status\": \"awaiting_user\"}\n```",
    ]
    monkeypatch.setattr(al, "send_request", _scripted_send(responses))

    result = al.run_agent_loop("delegate the survey", _make_skill(),
                               RecordingDispatcher(), auto_apply=True, max_steps=6)

    assert [call["tool"] for call in launched] == ["spawn_agent"], launched
    request = launched[0]["args"]["request"]
    assert request["goal"] == "survey the chess domain"
    assert request["brief"] == "read-only research, return a report"
    assert launched[0]["args"]["agent_slug"] == "dev_agent"

    transcript = "\n".join(m.get("content", "") for m in result.history)
    assert "loop_only" not in transcript, transcript
    assert "not by the dispatcher" not in transcript, transcript


def test_scenario_incomplete_markup_spawn_is_refused_with_guidance(monkeypatch):
    """Given the same dialect with no parameters, when the step runs, then
    nothing starts and the model is told which parameters are missing."""
    launched = _capture_launches(monkeypatch)
    empty_call = (
        f'<{MARK} calls>\n'
        f'<{MARK} invoke name="spawn_agent">\n'
        f'</{MARK} invoke>\n'
        f'</{MARK} calls>\n'
    )
    responses = [
        empty_call,
        "Retrying with JSON.\n```json\n{\"tool\": \"current_workspace\", \"args\": {}}\n```",
        "Done.\n```json\n{\"loop_status\": \"awaiting_user\"}\n```",
    ]
    monkeypatch.setattr(al, "send_request", _scripted_send(responses))

    result = al.run_agent_loop("delegate the survey", _make_skill(),
                               RecordingDispatcher(), auto_apply=True, max_steps=6)

    assert launched == [], launched
    transcript = "\n".join(m.get("content", "") for m in result.history)
    assert "markup_invalid" in transcript
    assert "agent_slug" in transcript and "request" in transcript
