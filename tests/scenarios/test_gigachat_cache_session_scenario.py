# -*- coding: utf-8 -*-
"""Scenario: one GigaChat AI Studio dialog step, from prompt to accounting.

The catalog binds the provider's prompt cache to a dialogue and declares
that its prompt counter covers only the paid part of the input. A step must
carry the dialogue identity, report the whole prompt with an honest cached
share, and keep the same identity on the next step of the same dialogue so
the provider reuses one cache slot instead of starting cold.
"""

# SPDX-FileCopyrightText: 2026 SagaAI Platform, Deinekin T.V.
# SPDX-License-Identifier: PolyForm-Noncommercial-1.0.0

import json
from pathlib import Path

import pytest

from core.api_layer import _request_bearer
from core.statistics import cache_pct

ROOT = Path(__file__).resolve().parent.parent.parent
CATALOG_PATH = ROOT / "defaults" / "services" / "gigachat_ai_studio.json"

PROMPT = "# DevAgent - System Prompt\n\nYou are DevAgent."
MODEL = "GigaChat-4-708B-A41B"
PAID = 9499
CACHED = 32768


def _catalog():
    """Return the shipped GigaChat AI Studio catalog."""
    return json.loads(CATALOG_PATH.read_text(encoding="utf-8"))


def _usage(paid=PAID, cached=CACHED):
    return {
        "prompt_tokens": paid,
        "completion_tokens": 10,
        "prompt_tokens_details": {"cached_tokens": cached},
    }


class _Captured:
    """Stand-in for requests.post: records the call and answers 200."""

    def __init__(self, usage):
        self.calls = []
        self._usage = usage

    def __call__(self, url, **kwargs):
        self.calls.append({"url": url, "json": kwargs.get("json"),
                           "headers": dict(kwargs.get("headers") or {})})
        usage = self._usage

        class _Response:
            status_code = 200

            @staticmethod
            def json():
                return {
                    "choices": [{"message": {"role": "assistant",
                                             "content": "ok"}}],
                    "usage": usage,
                }

        return _Response()


def _request(session_id="thread-42", usage=None):
    """Build the request dict for one dialog step."""
    svc = _catalog()
    return {
        "svc": svc,
        "cfg": {svc["config_key"]: "k"},
        "svc_name": "gigachat_ai_studio",
        "model": MODEL,
        "base_url": svc["base_url"],
        "sys_text": PROMPT,
        "hist_msgs": [{"role": "user", "content": "Кто ты?", "_index": 0}],
        "user_content": "Кто ты?",
        "temp": 0.2,
        "max_tokens": 100,
        "native_function_tools": False,
        "tools_list": None,
        "max_tool_calls": None,
        "usage_callback": usage,
        "tool_choice": None,
        "json_schema": None,
        "assistant": {},
        "on_tool_call": None,
        "retry_callback": None,
        "session_id": session_id,
    }


@pytest.fixture()
def captured(monkeypatch):
    """Patch requests.post in the chat/completions transport."""
    def _make(usage=None):
        capture = _Captured(usage or _usage())
        import core.api_bearer as bearer_mod
        monkeypatch.setattr(bearer_mod.requests, "post", capture)
        return capture
    return _make


def test_step_carries_the_dialogue_identity(captured):
    """Given a dialogue, when the step is sent, then the header binds it."""
    capture = captured()
    _request_bearer(_request("thread-42"))
    headers = capture.calls[0]["headers"]
    assert headers.get("X-Session-ID") == "thread-42"
    # The provider header must never replace the credentials.
    assert headers.get("Authorization") == "Bearer k"


def test_step_reports_the_full_prompt_and_an_honest_share(captured):
    """The paid counter is restored to the whole prompt before reporting."""
    capture = captured()
    seen = []
    _request_bearer(_request("thread-42", usage=seen.append))
    # The header is not what restores the counter: accounting stands alone.
    assert capture.calls[0]["headers"]["X-Session-ID"] == "thread-42"
    assert len(seen) == 1, seen
    token = seen[0]
    assert token["in"] == PAID + CACHED
    assert token["cache"] == CACHED
    assert token["out"] == 10
    share = cache_pct(token["cache"], token["in"])
    assert 0 < share < 100, share


def test_second_step_of_the_same_dialogue_reuses_the_cache_slot(captured):
    """Two steps of one dialogue must address the same provider cache slot."""
    capture = captured()
    first, second = _request("thread-42"), _request("thread-42")
    _request_bearer(first)
    _request_bearer(second)
    ids = [call["headers"].get("X-Session-ID") for call in capture.calls]
    assert ids == ["thread-42", "thread-42"]


def test_step_without_a_dialogue_sends_no_identity_header(captured):
    """No dialogue means no identity: a shared slot is worse than a cold one."""
    capture = captured()
    seen = []
    _request_bearer(_request("", usage=seen.append))
    assert "X-Session-ID" not in capture.calls[0]["headers"]
    # Accounting still restores the paid counter without the header.
    assert seen[0]["in"] == PAID + CACHED


def test_a_different_dialogue_gets_its_own_identity(captured):
    """Two dialogues must not share one provider cache slot."""
    capture = captured()
    _request_bearer(_request("thread-1"))
    _request_bearer(_request("thread-2"))
    ids = [call["headers"].get("X-Session-ID") for call in capture.calls]
    assert ids == ["thread-1", "thread-2"]
