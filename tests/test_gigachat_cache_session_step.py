# -*- coding: utf-8 -*-
"""The agent loop must bind its prompt cache to the dialogue.

A provider that keys its server-side prefix cache by a session header reuses
nothing when the header never arrives: every step of one dialogue starts a
cold cache slot and the whole prompt is paid again. The transport already
accepts a session id and the catalog already declares the header - the step
that calls the model is the missing link.

The provider reports its cached share in its own counter (GigaChat:
``usage.precached_prompt_tokens``); a transport that reads only the
OpenAI-shaped field reports zero for every step of a fully cached dialogue.
"""

# SPDX-FileCopyrightText: 2026 SagaAI Platform, Deinekin T.V.
# SPDX-License-Identifier: PolyForm-Noncommercial-1.0.0

from core.api_chat import report_chat_usage
from dev_agent.loop import steps as steps_pkg  # noqa: F401 - import side effect
from dev_agent.loop.state import AgentLoopState


class _Runtime:
    """Minimal loop runtime: records calls, never touches the network."""

    def __init__(self, captured):
        self.captured = captured
        self.lang = "ru"
        self.dispatcher = None

    def emit(self, state, event):
        return None

    def drain(self, state):
        return []

    def require_send_request(self):
        return self._send

    def _send(self, user_message, assistant, **kwargs):
        self.captured.append(kwargs)
        return "answer"


def _state(thread_id):
    state = AgentLoopState(task="t")
    state.thread_id = thread_id
    state.max_steps = 5
    state.user_message = "hello"
    return state


def _call_model(monkeypatch, thread_id):
    from dev_agent.loop.steps import models as models_mod

    captured = []
    runtime = _Runtime(captured)
    monkeypatch.setattr(models_mod, "refresh_context_snapshots", lambda s: None)
    monkeypatch.setattr(models_mod, "_outgoing_history", lambda s, a: [])
    monkeypatch.setattr(models_mod, "_persist_user_message", lambda s: None)
    monkeypatch.setattr(models_mod, "_append_assistant_message", lambda s, r: None)
    models_mod.call_model(_state(thread_id), runtime, {"model": "GigaChat"})
    return captured


def test_step_passes_the_thread_as_session_id(monkeypatch):
    captured = _call_model(monkeypatch, "thread-42")
    assert captured, "the model was never called"
    assert captured[0].get("session_id") == "thread-42"


def test_step_without_a_thread_sends_no_session(monkeypatch):
    captured = _call_model(monkeypatch, "")
    assert captured[0].get("session_id") == ""


def test_empty_answer_retry_keeps_the_session_id():
    """A recovery call is the same dialogue and must reuse its cache slot."""
    from dev_agent.loop.steps import models as models_mod

    captured = []
    runtime = _Runtime(captured)
    answer = models_mod._retry_empty_answer(
        _state("thread-42"), runtime, {"model": "GigaChat"}, "", [],
        lambda t: None, lambda i: None, lambda i: None, lambda i: None,
    )
    assert captured, "the retry never called the model"
    assert captured[0].get("session_id") == "thread-42"
    assert answer == "answer"


# --- the provider's own cache counter ------------------------------------


def _usage(prompt_tokens, cached_tokens):
    return {"usage": {"prompt_tokens": prompt_tokens,
                      "completion_tokens": 5,
                      "precached_prompt_tokens": cached_tokens}}


def _report(data, service=None):
    seen = []
    report_chat_usage(seen.append, data, [], "answer", service=service)
    return seen[0]


def test_precached_tokens_are_read_as_the_cache():
    token = _report(_usage(1200, 8800), {"cache_exclusive_input": True})
    assert token["cache"] == 8800


def test_exclusive_precached_tokens_are_added_to_the_prompt():
    token = _report(_usage(1200, 8800), {"cache_exclusive_input": True})
    assert token["in"] == 10000


def test_precached_tokens_without_the_flag_stay_inclusive():
    token = _report(_usage(10000, 8800), {"name": "other"})
    assert token["in"] == 10000
    assert token["cache"] == 8800


def test_openai_shaped_details_still_win_when_present():
    data = {"usage": {"prompt_tokens": 10000, "completion_tokens": 5,
                      "prompt_tokens_details": {"cached_tokens": 7000},
                      "precached_prompt_tokens": 8800}}
    token = _report(data, {"name": "other"})
    assert token["cache"] == 7000
