# -*- coding: utf-8 -*-
"""Reasoning must not reach the history or the chat feed.

The transport strips chain-of-thought from a provider ``content`` field, but
the step is the seam where the text is persisted: a native-tool payload merged
after the transport, or a provider that answers through another route, would
otherwise store the model's private notes as dialogue. The next step then pays
for them again and reads them back as if the user had said them.
"""

# SPDX-FileCopyrightText: 2026 SagaAI Platform, Deinekin T.V.
# SPDX-License-Identifier: PolyForm-Noncommercial-1.0.0

import json

from dev_agent.agent_loop import AgentLoopState, step_agent_loop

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


def _run_answer(monkeypatch, answer):
    """Run one dialog step whose model returns *answer*."""
    import dev_agent.agent_loop as loop

    monkeypatch.setattr(loop, "send_request",
                        lambda user_message, assistant, **kwargs: answer)
    state = AgentLoopState(task="t", auto_apply=False)
    state.phase = "calling_llm"
    state.user_message = "t"
    events = []
    for _ in range(10):
        state = step_agent_loop(state, dispatcher=_FakeDispatcher(),
                                on_event=events.append)
        if state.phase in ("done", "error"):
            break
    return state, events


def _assistant_entries(state):
    return [m for m in state.history if m.get("role") == "assistant"]


def test_analysis_block_is_not_stored_in_history(monkeypatch):
    state, _ = _run_answer(
        monkeypatch, "<analysis>private reasoning</analysis>" + _DONE)
    stored = _assistant_entries(state)
    assert stored, "the assistant turn must still be recorded"
    assert "private reasoning" not in stored[-1]["content"]
    assert "<analysis>" not in stored[-1]["content"]


def test_reflection_block_is_not_emitted_to_the_chat(monkeypatch):
    state, events = _run_answer(
        monkeypatch, "<reflection>private reasoning</reflection>" + _DONE)
    feed = [e.get("text", "") for e in events if e.get("type") == "assistant_text"]
    assert feed, "the assistant text event must still be emitted"
    assert "private reasoning" not in "".join(feed)
    assert "private reasoning" not in (state.final_text or state.assistant_text or "")


def test_the_answer_itself_survives_the_cleanup(monkeypatch):
    state, _ = _run_answer(
        monkeypatch,
        "<analysis>plan the step</analysis>Готово: файл создан." + _DONE)
    stored = _assistant_entries(state)
    assert "Готово: файл создан." in stored[-1]["content"]
    assert "plan the step" not in stored[-1]["content"]


def test_plain_answer_is_byte_identical(monkeypatch):
    answer = "Обычный ответ без разметки." + _DONE
    state, _ = _run_answer(monkeypatch, answer)
    stored = _assistant_entries(state)
    assert stored[-1]["content"] == answer
