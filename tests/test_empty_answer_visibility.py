# -*- coding: utf-8 -*-
"""tests/test_empty_answer_visibility.py - an empty answer must be visible.

A model that answers with nothing at all left two blind spots in the chat:

* after the bounded retry the step ended as ``awaiting_user`` with no text
  and no event, so the dialog showed the user's own message and nothing
  else - it looked as if the agent had ignored the request;
* the feed skips an assistant message whose text is empty, even when that
  message carries step events, so the explanation never reached the screen.

These tests pin an explicit event for the exhausted empty answer and the
feed rule that keeps such a message visible.
"""
from __future__ import annotations

import json
import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from core.i18n import t  # noqa: E402
from dev_agent.agent_loop import AgentLoopState, step_agent_loop  # noqa: E402
from tests._st_mock import install_streamlit_mock  # noqa: E402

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
    state.user_message = "продолжай"
    events = []
    for _ in range(10):
        state = step_agent_loop(state, dispatcher=_FakeDispatcher(),
                                lang="English", on_event=events.append)
        if state.phase in ("done", "error"):
            break
    return state, calls, events


def _open_page():
    """Import the orchestrator page under the current streamlit double.

    A page imported by an earlier test keeps that test's double bound, so
    the ui.* modules are dropped first and the shared layer is rebound.
    """
    for name in list(sys.modules):
        if name == "ui" or name.startswith("ui."):
            del sys.modules[name]
    from ui.pages import orchestrator as orch_page
    from ui.pages import orchestrator_shared

    orchestrator_shared.bind_facade(orch_page)
    return orch_page


def test_exhausted_empty_answer_reports_a_reason(monkeypatch):
    """Given an answer that stays empty after the retry, when the step ends,
    then one event explains it instead of the step ending silently."""
    _state, calls, events = _run_to_terminal(monkeypatch, [""])

    assert len(calls) == 2, "the bounded retry must still happen exactly once"
    reasons = [e for e in events if e.get("type") == "error"]
    assert len(reasons) == 1, (
        f"a step with no visible answer must report why it stopped: {events}")
    message = str(reasons[0].get("error") or "")
    assert message == t("orch_empty_answer_exhausted", lang="English")


def test_guard_recovered_answer_does_not_report_exhaustion(monkeypatch):
    """A retry that brings text back never reports an exhausted answer."""
    _state, _calls, events = _run_to_terminal(
        monkeypatch, ["", _DONE + "Ответ после повтора."])

    assert not [e for e in events
                if e.get("type") == "error"
                and "no visible answer" in str(e.get("error") or "")]


def test_feed_keeps_an_empty_message_that_carries_events():
    """Given an assistant message with no text but with events, when it is
    rendered, then the step caption and its events reach the chat."""
    with install_streamlit_mock() as st:
        orch_page = _open_page()

        msg = {
            "role": "assistant",
            "content": "",
            "ts": "",
            "_events": [{"type": "error", "error": "Модель не дала ответа."}],
        }
        orch_page._render_history_message(
            "slug", "English", 1, msg, None, False)

    captions = [c[1][0] for c in st.calls if c[0] == "caption"]
    errors = [c[1][0] for c in st.calls if c[0] == "error"]
    assert captions, f"an eventful empty message must not vanish: {st.calls}"
    assert errors == ["Модель не дала ответа."], errors


def test_feed_still_hides_an_empty_message_without_events():
    """Guard: a message with neither text nor events stays hidden."""
    with install_streamlit_mock() as st:
        orch_page = _open_page()

        orch_page._render_history_message(
            "slug", "English", 1,
            {"role": "assistant", "content": "", "ts": ""}, None, False)

    assert not [c for c in st.calls if c[0] == "chat_message"], st.calls

# SPDX-FileCopyrightText: 2026 SagaAI Platform, Deinekin T.V.
# SPDX-License-Identifier: PolyForm-Noncommercial-1.0.0
