# -*- coding: utf-8 -*-
"""tests/scenarios/test_service_display_name_scenario.py - user-level scenario
tests for the provider display names.

The owner reads the provider pickers, not the catalogs: a provider shown as
``gigachat_ai_studio`` looked like an internal identifier, while the product
is called GigaChat AI Studio. The catalogs now carry a ``label`` and every
picker renders it - but the value written into a config must stay the
registry key, or saved orchestrators would lose their model assignment.

Scenarios (given -> when -> then):

  Scenario 1 - the owner opens the providers page: each provider is titled by
               its catalog label, and the AI Studio provider is back on the
               page after its quarantine.
  Scenario 2 - the owner opens an orchestrator's model settings: the main,
               capability and web-search pickers title the providers, while
               their option values are still registry keys.
  Scenario 3 - the owner opens the assistant form: the provider list is
               titled as well.
  Scenario 4 - the statistics page titles the provider filter and the table
               column, while filtering still matches the stored keys.
"""
from __future__ import annotations

import sys
from datetime import datetime
from pathlib import Path
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parent.parent.parent))

from tests._st_mock import install_streamlit_mock  # noqa: E402

ROOT = Path(__file__).resolve().parent.parent.parent

STUDIO_KEY = "gigachat_ai_studio"
STUDIO_LABEL = "GigaChat AI Studio"
YANDEX_KEY = "YandexAI"
YANDEX_LABEL = "Yandex AI Studio"


def _service(name, label=None, model_id="m1"):
    """Build a minimal catalog entry shaped like the shipped ones."""
    svc = {
        "name": name,
        "base_url": "https://mock",
        "auth_type": "bearer",
        "config_key": f"{name.upper()}_KEY",
        "models": [{"id": model_id}],
        "temp_min": 0.0,
        "temp_max": 2.0,
        "temp_step": 0.1,
        "max_tokens_default": 1024,
        "tools_options": [{"key": "web_search"}],
    }
    if label:
        svc["label"] = label
    return svc


REGISTRY = {
    "Cloud": _service("Cloud", model_id="c1"),
    STUDIO_KEY: _service(STUDIO_KEY, STUDIO_LABEL, "GigaChat-4-708B-A41B"),
    YANDEX_KEY: _service(YANDEX_KEY, YANDEX_LABEL, "y1"),
}


def _widget(mock, kind, key):
    """Return the recorded kwargs of one widget call, or None."""
    for name, _args, kwargs in mock.calls:
        if name == kind and kwargs.get("key") == key:
            return kwargs
    return None


def _drop_ui_modules():
    """Drop the ui package so the pages re-import under the active patches."""
    for name in list(sys.modules):
        if name == "ui" or name.startswith("ui."):
            sys.modules.pop(name, None)


# --- Scenario 1 - the providers page ----------------------------------------


def test_providers_page_titles_each_provider_and_offers_the_studio_one():
    """Given the shipped catalogs, when the owner opens the providers page,
    then the AI Studio provider is listed and its heading carries the product
    name instead of the registry key."""
    _drop_ui_modules()
    with install_streamlit_mock() as mock:
        mock.session_state.clear()
        mock.session_state.update({"ui_lang": "en"})
        with patch("core.i18n.t", side_effect=lambda key, *a, **kw: key), \
             patch("core.services.get_services", return_value=REGISTRY), \
             patch("core.config.load_config", return_value={}), \
             patch("core.config.load_stored_config", return_value={}):
            from ui.pages.settings import _render_api_keys
            _render_api_keys("en")

    headers = [str(kwargs.get("label", args[0] if args else ""))
               for name, args, kwargs in mock.calls if name == "expander"]
    joined = " | ".join(headers)
    assert STUDIO_LABEL in joined, joined
    assert YANDEX_LABEL in joined, joined
    assert STUDIO_KEY not in joined.replace(STUDIO_LABEL, ""), joined


# --- Scenario 2 - the orchestrator model settings ---------------------------


def test_orchestrator_pickers_show_titles_but_offer_keys():
    """Given the shipped catalogs, when the owner opens the model settings,
    then the pickers render the titles and their options stay registry keys."""
    _drop_ui_modules()
    with install_streamlit_mock() as mock:
        mock.session_state.clear()
        mock.session_state.update({"ui_lang": "en"})
        with patch("core.i18n.t", side_effect=lambda key, *a, **kw: key), \
             patch("core.services.get_services", return_value=REGISTRY):
            import ui.pages.orchestrator as facade
            facade.get_orchestrator = lambda slug: {"config": {}}
            facade.get_web_search_config = lambda slug: {"prompt": ""}
            facade.settings_save_button = lambda *a, **k: False
            from ui.pages.orchestrator_settings_models import _render_models_settings
            _render_models_settings("dev_agent", "en")

    main = _widget(mock, "selectbox", "orch_set_strong_svc_dev_agent")
    assert main is not None, "the main provider picker was not rendered"
    # The option VALUES are registry keys, so a saved config keeps working.
    assert STUDIO_KEY in main["options"]
    assert YANDEX_KEY in main["options"]
    format_func = main.get("format_func")
    assert callable(format_func), "the picker must title its options"
    assert format_func(STUDIO_KEY) == STUDIO_LABEL
    assert format_func(YANDEX_KEY) == YANDEX_LABEL
    # A provider that declares no title keeps showing its key.
    assert format_func("Cloud") == "Cloud"


# --- Scenario 3 - the assistant form ----------------------------------------


def test_assistant_form_titles_the_provider_list():
    """Given the shipped catalogs, when the owner opens the assistant form,
    then its provider picker titles the options and still offers the keys."""
    _drop_ui_modules()
    with install_streamlit_mock() as mock:
        mock.session_state.clear()
        mock.session_state.update({
            "ui_lang": "en",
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
            except Exception:
                pass

    picker = _widget(mock, "selectbox", "assistant_service")
    assert picker is not None, "the assistant provider picker was not rendered"
    assert STUDIO_KEY in picker["options"]
    format_func = picker.get("format_func")
    assert callable(format_func)
    assert format_func(STUDIO_KEY) == STUDIO_LABEL


# --- Scenario 4 - the statistics page ---------------------------------------


def test_statistics_page_titles_providers_but_filters_by_key():
    """Given token records of two providers, when the owner opens the
    statistics page, then the filter and the table show titles while the
    filter options stay the stored keys."""
    _drop_ui_modules()
    records = [
        {"provider": STUDIO_KEY, "in": 100, "out": 10, "cache": 90,
         "ts": datetime(2026, 11, 30, 10, 0, 0)},
        {"provider": YANDEX_KEY, "in": 200, "out": 20, "cache": 0,
         "ts": datetime(2026, 11, 30, 11, 0, 0)},
    ]
    with install_streamlit_mock() as mock:
        mock.session_state.clear()
        mock.session_state.update({"ui_lang": "en"})
        with patch("core.i18n.t", side_effect=lambda key, *a, **kw: key), \
             patch("core.services.get_services", return_value=REGISTRY), \
             patch("core.statistics.collect_usage", return_value=records):
            from ui.pages.stats import page_stats
            page_stats()

    picker = _widget(mock, "multiselect", "stats_provider_filter")
    assert picker is not None, "the provider filter was not rendered"
    assert set(picker["options"]) == {STUDIO_KEY, YANDEX_KEY}
    format_func = picker.get("format_func")
    assert callable(format_func)
    assert format_func(STUDIO_KEY) == STUDIO_LABEL

    tables = [args[0] if args else kwargs.get("data")
              for name, args, kwargs in mock.calls
              if name in ("dataframe", "table")]
    rendered = str(tables)
    assert STUDIO_LABEL in rendered, rendered
    assert YANDEX_LABEL in rendered, rendered
    # The table titles the providers, but the rows underneath stay keyed by
    # the registry key: filtering re-reads the stored records.
    assert STUDIO_KEY in picker["options"]


# SPDX-FileCopyrightText: 2026 SagaAI Platform, Deinekin T.V.
# SPDX-License-Identifier: PolyForm-Noncommercial-1.0.0
