# -*- coding: utf-8 -*-
"""tests/test_bearer_reasoning_effort.py - reasoning depth on chat/completions.

Cloud.ru and GigaChat AI Studio carry the reasoning level in a plain
``reasoning_effort`` field at the root of the request body. This module pins
the layers that make the field reach the wire:

* the service catalogs that declare the control and the per-model limits;
* ``core.services`` that reads them - an empty per-model list is authoritative
  and a catalog ``reasoning_effort_default`` is obeyed verbatim;
* the resolver in ``core.api_chat`` and the ``_request_bearer`` assembly that
  merge the level into both the single request and the native tool loop, and
  drop a level the model does not accept.
"""
import json
import sys
from pathlib import Path

from core.api_chat import bearer_reasoning_effort, build_chat_payload
from core.services import (
    default_reasoning_effort,
    get_model_reasoning_effort_options,
    get_services,
)

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

#: The levels every gateway offering the control accepts; an empty value means
#: "send no field at all".
EFFORTS = ["", "none", "low", "medium", "high"]

#: Model of the Cloud catalog that declares its own effort options.
CLOUD_FLAGSHIP = "GigaChat/GigaChat-4-708B-A41"
#: Cloud models that accept the field but never reason, so they declare [].
CLOUD_NO_CONTROL = (
    "ai-sage/GigaChat3.5-432B-A28B",
    "GigaChat/GigaChat-3-Pro",
    "ai-sage/GigaChat3-10B-A1.8B",
)


def _service(name: str) -> dict:
    """Return the shipped catalog of one service."""
    return get_services().get(name) or {}


def _selector_field(svc: dict) -> dict:
    """Return the reasoning-effort extra field declared by a catalog."""
    fields = {field.get("key"): field for field in svc.get("extra_fields") or []}
    return fields.get("reasoning_effort") or {}


def _cloud_request(**overrides) -> dict:
    """Build the request dict ``_request_bearer`` receives."""
    base = {
        "auth_type": "bearer", "svc_name": "Cloud", "svc": _service("Cloud"),
        "cfg": {}, "base_url": "https://gateway/v1/chat/completions",
        "model": CLOUD_FLAGSHIP, "sys_text": "sys", "hist_msgs": [],
        "user_content": "hi", "temp": 0.2, "max_tokens": 100,
        "tools_list": [], "max_tool_calls": None, "usage_callback": None,
        "tool_choice": None, "reasoning_effort": None,
        "incomplete_callback": None, "native_function_tools": False,
        "assistant": {}, "on_tool_call": None, "json_schema": None,
        "session_id": "", "retry_callback": None,
    }
    base.update(overrides)
    return base


def _ok_response():
    """Return a minimal successful chat/completions response mock."""
    from unittest.mock import MagicMock

    response = MagicMock()
    response.status_code = 200
    response.json.return_value = {
        "choices": [{"message": {"role": "assistant", "content": "ok"}}],
        "usage": {"prompt_tokens": 5, "completion_tokens": 2},
    }
    return response


def _posted_body(**overrides) -> dict:
    """Run one bearer request and return the body that reached the wire."""
    from unittest.mock import patch

    from core.api_layer import _request_bearer

    with patch("core.api_layer._svc_key", return_value="key"), \
         patch("core.api_bearer.requests.post", return_value=_ok_response()) as post:
        _request_bearer(_cloud_request(**overrides))
    return post.call_args[1]["json"]


def test_cloud_declares_the_reasoning_selector():
    """The Cloud catalog offers the level with a documented default."""
    field = _selector_field(_service("Cloud"))
    assert field, "Cloud must declare a reasoning_effort selector"
    assert field.get("type") == "select"
    assert field.get("options") == EFFORTS
    assert field.get("default") == "high"
    assert set(field.get("tooltip") or {}) == {"en", "ru"}


def test_cloud_marks_the_models_without_effort_control():
    """Only the reasoning GigaChat checkpoint carries its own option list."""
    svc = _service("Cloud")
    declared = {m.get("id"): m.get("reasoning_effort_options", "absent")
                for m in svc.get("models") or []}
    assert declared[CLOUD_FLAGSHIP] == EFFORTS
    for model_id in CLOUD_NO_CONTROL:
        assert declared[model_id] == [], model_id
    # Other families of the same gateway keep the service-wide selector.
    assert declared.get("openai/gpt-5.4") == "absent"


def test_ai_studio_selector_covers_every_model():
    """Every AI Studio model accepts the field, so none restricts the list."""
    svc = _service("gigachat_ai_studio")
    field = _selector_field(svc)
    assert field.get("options") == EFFORTS
    assert field.get("default") == "high"
    for model in svc.get("models") or []:
        assert "reasoning_effort_options" not in model, model.get("id")
        assert get_model_reasoning_effort_options(svc, model.get("id")) == EFFORTS


def test_both_catalog_copies_carry_the_same_content():
    """The legacy services/ copy and the shipped defaults/ copy must match."""
    root = Path(__file__).resolve().parent.parent
    for name in ("cloud.json", "gigachat_ai_studio.json"):
        legacy = json.loads((root / "services" / name).read_text(encoding="utf-8"))
        shipped = json.loads((root / "defaults" / "services" / name).read_text(encoding="utf-8"))
        assert legacy == shipped, name


def test_empty_model_list_does_not_inherit_the_service_selector():
    """A model that declares [] has no effort control, whatever the service says."""
    svc = _service("Cloud")
    assert get_model_reasoning_effort_options(svc, CLOUD_NO_CONTROL[0]) == []
    assert bearer_reasoning_effort({}, "Cloud", "high", CLOUD_NO_CONTROL[0], svc) == ""


def test_declared_catalog_default_is_obeyed():
    """Both catalogs state high, so the selector opens on high."""
    assert default_reasoning_effort(_service("Cloud"), strong=True,
                                    model=CLOUD_FLAGSHIP) == "high"
    studio = _service("gigachat_ai_studio")
    assert default_reasoning_effort(studio, strong=False,
                                    model="GigaChat-3-Lightning") == "high"


def test_an_explicitly_empty_default_is_obeyed():
    """A catalog may keep the provider default by declaring an empty one."""
    svc = {
        "extra_fields": [{"key": "reasoning_effort", "type": "select",
                          "options": EFFORTS}],
        "reasoning_effort_default": "",
    }
    assert default_reasoning_effort(svc, strong=True) == ""


def test_catalog_without_a_declared_default_keeps_the_previous_rule():
    """Yandex declares no default, so nothing about it changes."""
    svc = _service("YandexAI")
    assert "reasoning_effort_default" not in svc
    assert default_reasoning_effort(svc, strong=True, model="yandexgpt-5-pro") == "high"
    assert default_reasoning_effort(svc, strong=False, model="yandexgpt-5-pro") == "high"


def test_resolver_prefers_the_per_request_level():
    """The assistant or orchestrator card wins over the stored provider config."""
    svc = _service("Cloud")
    assert bearer_reasoning_effort({"Cloud_reasoning_effort": "low"}, "Cloud",
                                   "high", "openai/gpt-5.4", svc) == "high"


def test_resolver_falls_back_to_the_stored_level():
    """Without a card value the stored provider config decides."""
    svc = _service("Cloud")
    assert bearer_reasoning_effort({"Cloud_reasoning_effort": "medium"}, "Cloud",
                                   None, "openai/gpt-5.4", svc) == "medium"


def test_resolver_drops_an_unknown_level():
    """A level the gateway rejects is never sent, and a bare model gets none."""
    svc = _service("Cloud")
    for rejected in ("xhigh", "max", "minimal", "auto", "default"):
        assert bearer_reasoning_effort({}, "Cloud", rejected,
                                       "openai/gpt-5.4", svc) == "", rejected
    assert bearer_reasoning_effort({}, "Cloud", "high", CLOUD_NO_CONTROL[0], svc) == ""


def test_resolver_ignores_a_service_without_the_control():
    """A catalog that never declared the control receives no field."""
    plain = {"models": [{"id": "m", "context_window": 8192}]}
    assert bearer_reasoning_effort({"Plain_reasoning_effort": "high"}, "Plain",
                                   "high", "m", plain) == ""


def test_single_request_carries_the_resolved_level():
    """The plain chat/completions request sends the level in the body root."""
    assert _posted_body(reasoning_effort="medium")["reasoning_effort"] == "medium"


def test_single_request_omits_the_field_when_nothing_is_selected():
    """An unset or invalid level leaves the request body untouched."""
    assert "reasoning_effort" not in _posted_body()
    assert "reasoning_effort" not in _posted_body(reasoning_effort="xhigh")
    assert "reasoning_effort" not in _posted_body(model=CLOUD_NO_CONTROL[0],
                                                  reasoning_effort="high")


def test_tool_loop_carries_the_resolved_level():
    """The native function loop sends the same field as the single request."""
    tools = [{"type": "function", "name": "probe", "description": "d",
              "parameters": {"type": "object", "properties": {}}}]
    body = _posted_body(native_function_tools=True, tools_list=tools,
                        reasoning_effort="high")
    assert body["reasoning_effort"] == "high"


def test_catalog_extra_payload_survives_the_merge():
    """The level joins the provider's own extra fields instead of replacing them."""
    payload, _ = build_chat_payload(
        "m", [{"role": "user", "content": "x"}], 0.2,
        extra_payload={"reasoning_effort": "low", "service_tier": "default"},
    )
    assert payload["reasoning_effort"] == "low"
    assert payload["service_tier"] == "default"


def test_orchestrator_card_picks_up_the_catalog_default():
    """The orchestrator card carries high unless the owner chose otherwise."""
    from core.orchestrator_payload import resolve_reasoning_effort

    svc = _service("Cloud")
    assert resolve_reasoning_effort({}, "strong_reasoning_effort", svc, True,
                                    CLOUD_FLAGSHIP) == "high"
    assert resolve_reasoning_effort({"strong_reasoning_effort": "none"},
                                    "strong_reasoning_effort", svc, True,
                                    CLOUD_FLAGSHIP) == "none"
    assert resolve_reasoning_effort({}, "strong_reasoning_effort", svc, True,
                                    CLOUD_NO_CONTROL[0]) == ""


def test_settings_selector_opens_on_the_catalog_default():
    """The settings selector shows high and disappears without an option list."""
    from tests._st_mock import install_streamlit_mock

    for name in [n for n in list(sys.modules) if n == "ui" or n.startswith("ui.")]:
        sys.modules.pop(name, None)
    with install_streamlit_mock() as st_mock:
        st_mock.session_state.clear()
        st_mock.session_state.update({"ui_lang": "English"})
        import ui.pages.orchestrator as facade
        import ui.pages.orchestrator_settings_models as mod

        mod.st = st_mock
        facade.st = st_mock
        svc = _service("Cloud")
        value = mod._render_reasoning_effort("slug", "English", svc, CLOUD_FLAGSHIP,
                                             "", "strong_re", True)
        assert value == "high"
        shown = [kwargs.get("options") for name, _, kwargs in st_mock.calls
                 if name == "selectbox"]
        assert shown == [EFFORTS]

        st_mock.calls.clear()
        assert mod._render_reasoning_effort("slug", "English", svc, CLOUD_NO_CONTROL[0],
                                            "", "strong_re", True) == ""
        assert not [c for c in st_mock.calls if c[0] == "selectbox"]
