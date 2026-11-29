# -*- coding: utf-8 -*-
"""tests/scenarios/test_reasoning_effort_scenario.py - user-level scenarios
for choosing the reasoning depth on the OpenAI-compatible gateways.

The owner picks a level on the assistant card or in the orchestrator model
settings; the platform must then send it as a plain ``reasoning_effort``
field of the chat/completions body - and must send nothing at all when the
model has no such control, because a gateway rejects an unknown level.

Scenarios (given -> when -> then), driven through the public entry point
``core.api_layer.send_request`` on a mocked HTTP transport:

  Scenario 1 - Cloud assistant: the card carries ``medium``, the request
               body carries ``reasoning_effort: medium`` next to the
               conversation, and the answer comes back untouched.
  Scenario 2 - a Cloud model without the control: the same card level is
               dropped instead of being sent.
  Scenario 3 - GigaChat AI Studio: the card level reaches the body root of
               the AI Studio endpoint.
  Scenario 4 - no level chosen anywhere: the body stays free of the field,
               so the provider keeps its own default.
"""
from __future__ import annotations

import copy
import json
import sys
from pathlib import Path
from unittest.mock import MagicMock

import pytest

ROOT = Path(__file__).resolve().parent.parent.parent
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

CLOUD_ENDPOINT = "https://foundation-models.api.cloud.ru/v1/chat/completions"
CLOUD_MODEL = "GigaChat/GigaChat-4-708B-A41"
CLOUD_NO_CONTROL_MODEL = "ai-sage/GigaChat3.5-432B-A28B"
AI_STUDIO_ENDPOINT = "https://api.aistudio.giga.chat/v1/chat/completions"
AI_STUDIO_MODEL = "GigaChat-4-708B-A41B"


def _service(name: str) -> dict:
    """Load one shipped service definition."""
    return json.loads((ROOT / "services" / name).read_text(encoding="utf-8"))


def _assistant(service: str, model: str, **overrides) -> dict:
    """An assistant card bound to one service and model."""
    card = {
        "id": "depth_bot",
        "slug": "depth_bot",
        "service": service,
        "model": model,
        "temperature": 0.2,
        "text": "You answer briefly.",
        "tools": [],
        "max_tool_calls": 3,
    }
    card.update(overrides)
    return card


def _answer(text: str = "ok") -> MagicMock:
    """A successful chat/completions response."""
    resp = MagicMock()
    resp.ok = True
    resp.status_code = 200
    resp.json.return_value = {
        "choices": [{"finish_reason": "stop",
                     "message": {"role": "assistant", "content": text}}],
        "usage": {"prompt_tokens": 12, "completion_tokens": 3},
    }
    return resp


class Wire:
    """Mocked endpoint that snapshots every request body at send time."""

    def __init__(self):
        self.responses = []
        self.requests = []

    def post(self, url, headers=None, json=None, **kwargs):  # noqa: A002
        self.requests.append({"url": url, "headers": dict(headers or {}),
                              "json": copy.deepcopy(json)})
        if not self.responses:
            raise AssertionError("the code sent an unexpected extra request")
        return self.responses.pop(0)

    @property
    def bodies(self) -> list:
        return [request["json"] for request in self.requests]


@pytest.fixture()
def wire(monkeypatch, tmp_path):
    """Route every provider request through one mocked endpoint."""
    import os

    os.environ["SAGAAI_DATA_DIR"] = str(tmp_path / "data")
    import core.api_layer as api_layer

    services = {"Cloud": _service("cloud.json"),
                "gigachat_ai_studio": _service("gigachat_ai_studio.json")}
    cfg = {"CLOUD_API_KEY": "cloud-key",
           "GIGACHAT_AI_STUDIO_API_KEY": "ai-studio-key"}
    monkeypatch.setattr(api_layer, "get_services", lambda: services)
    monkeypatch.setattr(api_layer, "load_config", lambda: cfg)
    monkeypatch.setattr(api_layer, "load_assistant_files_context",
                        lambda *a, **k: "")
    endpoint = Wire()
    monkeypatch.setattr(api_layer.requests, "post", endpoint.post)
    return endpoint


# --- Scenario 1 - Cloud assistant with a chosen depth -----------------------


def test_scenario_cloud_assistant_sends_its_level(wire):
    """Given a Cloud assistant whose card carries ``medium``,
    when  the user sends a message,
    then  the body root carries ``reasoning_effort: medium`` and the answer
          is returned as the model wrote it."""
    from core.api_layer import send_request

    wire.responses = [_answer("Release 3.2.0 replaced GigaChat with Cloud.")]
    answer = send_request(
        "What replaced GigaChat?",
        assistant=_assistant("Cloud", CLOUD_MODEL, reasoning_effort="medium"),
    )

    assert answer == "Release 3.2.0 replaced GigaChat with Cloud."
    assert len(wire.requests) == 1
    request = wire.requests[0]
    assert request["url"] == CLOUD_ENDPOINT
    assert request["headers"]["Authorization"] == "Bearer cloud-key"
    assert request["json"]["reasoning_effort"] == "medium"
    assert request["json"]["model"] == CLOUD_MODEL
    assert request["json"]["messages"][-1]["content"] == "What replaced GigaChat?"


# --- Scenario 2 - a model without the control -------------------------------


def test_scenario_cloud_model_without_the_control_drops_the_level(wire):
    """Given a Cloud model that declares no reasoning control,
    when  the card still carries a level from another model,
    then  the field is absent from the body and the request succeeds."""
    from core.api_layer import send_request

    wire.responses = [_answer()]
    answer = send_request(
        "hi",
        assistant=_assistant("Cloud", CLOUD_NO_CONTROL_MODEL,
                             reasoning_effort="high"),
    )

    assert answer == "ok"
    assert "reasoning_effort" not in wire.bodies[0]


# --- Scenario 3 - GigaChat AI Studio ------------------------------------------


def test_scenario_ai_studio_assistant_sends_its_level(wire):
    """Given an AI Studio assistant whose card carries ``low``,
    when  the user sends a message,
    then  the AI Studio body root carries ``reasoning_effort: low``."""
    from core.api_layer import send_request

    wire.responses = [_answer("short answer")]
    answer = send_request(
        "Summarise the change",
        assistant=_assistant("gigachat_ai_studio", AI_STUDIO_MODEL,
                             reasoning_effort="low"),
    )

    assert answer == "short answer"
    request = wire.requests[0]
    assert request["url"] == AI_STUDIO_ENDPOINT
    assert request["headers"]["Authorization"] == "Bearer ai-studio-key"
    assert request["json"]["reasoning_effort"] == "low"


# --- Scenario 4 - nothing chosen ---------------------------------------------


def test_scenario_no_level_keeps_the_provider_default(wire):
    """Given a card without a level and no stored provider choice,
    when  the user sends a message,
    then  the field is absent, so the provider keeps its own default."""
    from core.api_layer import send_request

    wire.responses = [_answer()]
    send_request("hi", assistant=_assistant("Cloud", CLOUD_MODEL))

    assert "reasoning_effort" not in wire.bodies[0]


# --- Scenario 5 - a rejected level never reaches the wire --------------------


def test_scenario_unknown_level_is_never_sent(wire):
    """Given a card carrying a level the gateway does not accept,
    when  the user sends a message,
    then  the field is dropped instead of provoking a provider error."""
    from core.api_layer import send_request

    wire.responses = [_answer()]
    send_request("hi", assistant=_assistant("Cloud", CLOUD_MODEL,
                                            reasoning_effort="xhigh"))

    assert "reasoning_effort" not in wire.bodies[0]
