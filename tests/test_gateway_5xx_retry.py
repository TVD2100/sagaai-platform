# -*- coding: utf-8 -*-
"""tests/test_gateway_5xx_retry.py - a transient gateway failure must not
kill an agent run.

Providers sit behind gateways that sometimes answer 502/503/504 with a raw
HTML page before the request ever reaches the model. Such a response is not
a definitive provider answer: nothing was generated, nothing was billed. The
bearer transport and the chat tool loop therefore translate these statuses
into a retryable network failure, so the shared retry budget resends them;
after the budget is spent the caller sees a clean NetworkError instead of an
HTML dump in the chat feed.
"""

from unittest.mock import MagicMock, patch

import pytest

from core.api_errors import NetworkError, ProviderHTTPError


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


def _assistant():
    """A minimal assistant card for the bearer transport."""
    return {
        "service": "DeepSeek",
        "model": "deepseek-chat",
        "temperature": 0.3,
        "text": "System prompt.",
        "id": "gw-test",
    }


def _ok_resp(text="Ok"):
    resp = MagicMock()
    resp.status_code = 200
    resp.json.return_value = {"choices": [{"message": {"content": text}}]}
    return resp


def _gateway_resp(status):
    """A gateway error page: non-JSON body, raw HTML like a real 502/504."""
    resp = MagicMock()
    resp.status_code = status
    resp.json.side_effect = ValueError("not json")
    resp.text = (
        "<!DOCTYPE html><html><head><title>HTTP {status}</title>"
        "</head><body><h1>bad gateway</h1></body></html>"
    ).format(status=status)
    return resp


def test_bearer_request_survives_a_504_after_retries():
    """Two transient 504 gateway pages are resent; the third attempt answers."""
    from core.api_layer import send_request

    retry_events = []
    with patch("core.api_layer.get_services", return_value=_SVC), \
         patch("core.api_layer.load_config", return_value=_CFG), \
         patch("core.api_layer.load_skill_files_context", return_value=""), \
         patch("core.api_layer.requests.post",
               side_effect=[_gateway_resp(504), _gateway_resp(504),
                            _ok_resp("Ok")]) as mock_post:
        result = send_request("Question?", _assistant(),
                              retry_callback=retry_events.append)

    assert result == "Ok"
    assert mock_post.call_count == 3
    assert [e["attempt"] for e in retry_events] == [1, 2]
    assert all(e["attempts"] == 3 for e in retry_events)


def test_exhausted_504_raises_a_clean_network_error():
    """After the budget the caller sees NetworkError, never an HTML dump."""
    from core.api_layer import send_request

    with patch("core.api_layer.get_services", return_value=_SVC), \
         patch("core.api_layer.load_config", return_value=_CFG), \
         patch("core.api_layer.load_skill_files_context", return_value=""), \
         patch("core.api_layer.requests.post",
               side_effect=lambda *a, **k: _gateway_resp(504)) as mock_post:
        with pytest.raises(NetworkError) as exc_info:
            send_request("Question?", _assistant())

    assert mock_post.call_count == 3
    assert exc_info.value.attempts == 3
    assert "<html" not in str(exc_info.value)
    assert "504" in str(exc_info.value)


def test_definitive_500_stays_unretried():
    """A definitive provider error is reported after exactly one call."""
    from core.api_layer import send_request

    with patch("core.api_layer.get_services", return_value=_SVC), \
         patch("core.api_layer.load_config", return_value=_CFG), \
         patch("core.api_layer.load_skill_files_context", return_value=""), \
         patch("core.api_layer.requests.post",
               side_effect=[_gateway_resp(500)]) as mock_post:
        with pytest.raises(ProviderHTTPError):
            send_request("Question?", _assistant())

    assert mock_post.call_count == 1


def test_chat_tool_loop_resends_a_transient_502():
    """The native chat tool loop shares the same gateway retry policy."""
    from core.assistant_tools import _post_chat_completions

    ok_body = {"choices": [{"message": {"content": "ok"}}]}
    ok_resp = MagicMock()
    ok_resp.status_code = 200
    ok_resp.json.return_value = ok_body

    with patch("core.assistant_tools.requests.post",
               side_effect=[_gateway_resp(502), _gateway_resp(502),
                            ok_resp]) as mock_post:
        data = _post_chat_completions(
            "https://example.invalid/chat", "key", {"model": "m"},
            "TestSvc")

    assert data == ok_body
    assert mock_post.call_count == 3


# SPDX-FileCopyrightText: 2026 SagaAI Platform, Deinekin T.V.
# SPDX-License-Identifier: PolyForm-Noncommercial-1.0.0
