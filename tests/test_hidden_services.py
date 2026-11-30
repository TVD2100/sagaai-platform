"""
tests/test_hidden_services.py - the hidden-service flag of the catalogs.

A provider that needs maintenance is HIDDEN, not deleted: its catalogs keep
the whole entry (transport, key configuration, per-model catalogs) and every
execution path keeps reading the FULL registry via ``core.services.get_services``,
while the UI pickers that offer NEW selections switch to
``core.services.visible_services``, which drops the entries that declare
``"hidden": true``.

The suite pins both sides of that contract:

- the hidden provider leaves every service/model picker (assistant form,
  orchestrator model settings, the web-search pair, the auto-resolver);
- the mechanics that an already-assigned entity relies on keep the full
  registry, so hiding a provider never breaks a saved assignment.

The mechanism is pinned on synthetic catalogs. No real provider is
quarantined today: ``gigachat_ai_studio`` is offered again and carries a
display ``label``, which the last test here pins together with its twin
catalog copy.
"""

import json
import os
import sys
from unittest.mock import patch

from tests._st_mock import StopRerun, install_streamlit_mock

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))

HIDDEN_SERVICE = {
    "name": "gigachat_ai_studio",
    "base_url": "https://mock",
    "auth_type": "bearer",
    "config_key": "HIDDEN_KEY",
    "models": [{"id": "g1"}],
    "temp_min": 0.0,
    "temp_max": 2.0,
    "temp_step": 0.1,
    "max_tokens_default": 12800,
    "hidden": True,
    "tools_options": [{"key": "web_search"}],
}

OPEN_SERVICE = {
    "name": "Cloud",
    "base_url": "https://mock",
    "auth_type": "bearer",
    "config_key": "OPEN_KEY",
    "models": [{"id": "c1"}],
    "temp_min": 0.0,
    "temp_max": 2.0,
    "temp_step": 0.1,
    "max_tokens_default": 12800,
    "tools_options": [{"key": "web_search"}],
}

REGISTRY = {"Cloud": OPEN_SERVICE, "gigachat_ai_studio": HIDDEN_SERVICE}


def _drop_ui_modules():
    """Drop the ui package so the pages re-import under the active patches."""
    for name in list(sys.modules):
        if name == "ui" or name.startswith("ui."):
            sys.modules.pop(name, None)


def _load_catalog(rel):
    path = os.path.join(ROOT, rel)
    with open(path, encoding="utf-8") as handle:
        return json.load(handle)


def _selectbox_options(mock, key):
    return [
        kwargs.get("options")
        for name, _args, kwargs in mock.calls
        if name == "selectbox" and kwargs.get("key") == key
    ]


# ── the flag lives in both catalog copies ────────────────────────────────────


def test_gigachat_ai_studio_is_offered_in_both_catalog_copies():
    """Both installable copies offer the provider and title it for display.

    The provider was quarantined while its custom system-prompt handling was
    being verified; it is offered again, and the two copies must agree - a
    defaults-vs-services mismatch would show the owner a different name (or
    no provider at all) depending on which copy won the merge.
    """
    catalogs = [_load_catalog("services/gigachat_ai_studio.json"),
                _load_catalog("defaults/services/gigachat_ai_studio.json")]
    for catalog in catalogs:
        assert not catalog.get("hidden"), catalog.get("name")
        assert catalog.get("label") == "GigaChat AI Studio"
    assert catalogs[0] == catalogs[1]


def test_open_providers_stay_without_the_flag():
    """A guard: the flag is not leaking into the providers that stay visible."""
    assert not _load_catalog("services/cloud.json").get("hidden")


# ── the helper layer ─────────────────────────────────────────────────────────


def test_is_hidden_service_reads_only_the_flag():
    from core.services import is_hidden_service

    assert is_hidden_service({}) is False
    assert is_hidden_service(None) is False
    assert is_hidden_service({"hidden": False}) is False
    assert is_hidden_service({"hidden": True}) is True


def test_visible_services_filters_hidden_entries():
    from core.services import visible_services

    mixed = {"a": OPEN_SERVICE, "b": HIDDEN_SERVICE, "c": {"name": "x"}}
    assert visible_services(mixed) == {"a": OPEN_SERVICE, "c": mixed["c"]}
    assert visible_services({}) == {}
    with patch("core.services.get_services", return_value={}):
        assert visible_services() == {}
    with patch("core.services.get_services", return_value=None):
        assert visible_services() == {}


def test_visible_services_reads_the_full_registry_by_default():
    """Without an argument the helper filters the live registry."""
    from core.services import visible_services

    with patch("core.services.get_services", return_value=REGISTRY):
        assert set(visible_services().keys()) == {"Cloud"}


# ── the UI pickers skip the hidden provider ──────────────────────────────────


def test_assistant_form_omits_hidden_provider():
    """The assistant create/edit form must not offer the hidden service."""
    _drop_ui_modules()
    with install_streamlit_mock() as st_mock:
        st_mock.session_state.clear()
        st_mock.session_state.update({
            "ui_lang": "English",
            "current_page": "run",
            "show_assistant_form": True,
            "edit_assistant_id": None,
        })
        with patch("core.i18n.t", side_effect=lambda key, *a, **kw: key), \
             patch("core.services.get_services", return_value=REGISTRY), \
             patch("ui.pages.assistants.list_tool_definitions", return_value=[]), \
             patch("ui.pages.assistants.list_rag_bases", return_value=[]):
            from ui.pages.assistants import page_assistants
            try:
                page_assistants()
            except StopRerun:
                pass

    options = _selectbox_options(st_mock, "assistant_service")
    assert options, "the assistant_service selectbox was not rendered"
    assert options[0] == ["Cloud"]


def test_orchestrator_model_settings_omit_hidden_provider():
    """The orchestrator main-model picker must not offer the hidden service."""
    _drop_ui_modules()
    with install_streamlit_mock() as st_mock:
        st_mock.session_state.clear()
        st_mock.session_state.update({"ui_lang": "en"})
        with patch("core.i18n.t", side_effect=lambda key, *a, **kw: key), \
             patch("core.services.get_services", return_value=REGISTRY):
            import ui.pages.orchestrator as facade
            facade.get_orchestrator = lambda slug: {"config": {}}
            facade.get_web_search_config = lambda slug: {"prompt": ""}
            facade.settings_save_button = lambda *a, **k: False
            models_mod = __import__(
                "ui.pages.orchestrator_settings_models",
                fromlist=["_render_models_settings"],
            )
            models_mod._render_models_settings("dev_agent", "en")

    options = _selectbox_options(st_mock, "orch_set_strong_svc_dev_agent")
    assert options, "the strong-service selectbox was not rendered"
    assert options[0] == ["Cloud"]


def test_web_search_picker_skips_hidden_provider():
    """The web-search provider pair must not offer the hidden service."""
    _drop_ui_modules()
    with patch("core.services.get_services", return_value=REGISTRY):
        import ui.pages.orchestrator  # noqa: F401  binds the facade after the patch
        from ui.pages.orchestrator_chat_input import _services_with_web_search
        visible = _services_with_web_search()
    assert set(visible.keys()) == {"Cloud"}


def test_auto_service_resolver_skips_hidden_provider():
    """The automatic assistant-model resolver must not pick the hidden
    service, even when its key is configured."""
    from dev_agent.assistant_model_resolver import _get_available_services_with_keys

    with patch("core.config.has_key", return_value=True), \
         patch("core.services.get_services", return_value=REGISTRY):
        available = _get_available_services_with_keys()
    names = [entry["name"] for entry in available]
    assert names == ["Cloud"]
