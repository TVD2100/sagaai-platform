# -*- coding: utf-8 -*-
"""tests/scenarios/test_gateway_504_agent_loop_scenario.py - the run must
continue after a tool result even when the next model call hits a gateway
502/504 page.

The scenario walks the public loop entry point the way a user experiences
it: the loop executes a tool result, the follow-up LLM call gets two
simulated gateway 504 pages (raw HTML bodies), the shared retry budget
resends the request through the production wiring, the third attempt
answers, and the dialog reaches its normal stop instead of silently dying
without a done/error event.
"""

import json
from unittest.mock import MagicMock, patch

import pytest


@pytest.fixture(autouse=True)
def fast_retries(monkeypatch):
    """Keep the retry budget instant for the whole module."""
    monkeypatch.setenv("SAGAAI_NETWORK_RETRY_DELAY", "0")
    monkeypatch.setenv("SAGAAI_NETWORK_RETRY_ATTEMPTS", "3")


_SVC = {
    "DeepSeek": {
        "auth_type": "bearer",
        "base_url": "https://api.deepseek.com/v1/chat/completions",
        "config_key": "deepseek_key",
        "temp_default": 0.7,
    }
}
_CFG = {"deepseek_key": "sk-test-key"}


def _gateway_resp(status):
    """A gateway error page: non-JSON body, raw HTML like a 502/504 page."""
    resp = MagicMock()
    resp.status_code = status
    resp.json.side_effect = ValueError("not json")
    resp.text = "<!DOCTYPE html><html><body>bad gateway</body></html>"
    return resp


def _ok_resp(text):
    resp = MagicMock()
    resp.status_code = 200
    resp.json.return_value = {"choices": [{"message": {"content": text}}]}
    return resp


def test_scenario_tool_result_then_gateway_504_recovers(monkeypatch):
    """Given a tool result, when the next model call hits 504 twice, then
    the run retries transparently and reaches its normal stop."""
    import dev_agent.agent_loop as loop
    from core.api_layer import send_request as real_send_request
    from dev_agent.agent_loop import AgentLoopState, step_agent_loop

    tool_call = '```json\n{"tool": "read_file", "args": {"path": "x.py"}}\n```'
    final_text = json.dumps({"loop_status": "awaiting_user"}) + " Done."

    assistant = {
        "service": "DeepSeek",
        "model": "deepseek-chat",
        "temperature": 0.3,
        "text": "System prompt.",
        "id": "scenario",
    }

    def production_send(user_message, assistants_card, **kwargs):
        return real_send_request(user_message, assistants_card, **kwargs)

    monkeypatch.setattr(loop, "send_request", production_send)

    state = AgentLoopState(task="read a file and finish", auto_apply=False)
    state.phase = "calling_llm"
    state.user_message = "read a file and finish"
    state.strong_assistant = assistant
    state.weak_assistant = assistant

    class _Core:
        def set_history(self, *a, **k):
            pass

        def set_send_request(self, *a, **k):
            pass

    class _Dispatcher:
        core = _Core()

        def dispatch(self, tool, args):
            return {"ok": True, "tool": tool}

        def dispatch_json(self, call):
            return {"ok": True, "tool": call.get("tool", "")}

    events = []
    dispatcher = _Dispatcher()

    with patch("core.api_layer.get_services", return_value=_SVC), \
         patch("core.api_layer.load_config", return_value=_CFG), \
         patch("core.api_layer.load_skill_files_context", return_value=""), \
         patch("core.api_layer.requests.post",
               side_effect=[_ok_resp(tool_call),
                            _gateway_resp(504), _gateway_resp(504),
                            _ok_resp(final_text)]):
        # The loop executes one phase per step; keep stepping until the
        # run reaches a terminal phase. The tool result must be followed by
        # another model call - not a silent stop.
        for _ in range(10):
            state = step_agent_loop(state, dispatcher=dispatcher,
                                    on_event=events.append)
            if state.phase in ("done", "error"):
                break

    assert state.phase == "done"
    retries = [e for e in events if e.get("type") == "retrying_llm"]
    assert [e["attempt"] for e in retries] == [1, 2]
    assistant_msgs = [m for m in state.history if m.get("role") == "assistant"]
    assert any("Done." in m.get("content", "") for m in assistant_msgs)


# SPDX-FileCopyrightText: 2026 SagaAI Platform, Deinekin T.V.
# SPDX-License-Identifier: PolyForm-Noncommercial-1.0.0
