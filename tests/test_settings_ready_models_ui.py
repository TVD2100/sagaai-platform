# -*- coding: utf-8 -*-
"""tests/test_settings_ready_models_ui.py - ready-models selector on the providers page.

The providers page (Settings) carries, per provider, the list of models an
orchestrator may be assigned. This file exercises the page through the
Streamlit mock: the selector offers exactly the catalog models, its default
is the stored choice, Save persists the pick, and Reset returns the bundled
list.
"""
from __future__ import annotations

import importlib
import sys
from pathlib import Path
from unittest.mock import patch

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from tests._st_mock import install_streamlit_mock  # noqa: E402

SAMPLE_SERVICE = {
    "auth_type": "bearer",
    "base_url": "https://mock",
    "config_key": "test_key",
    "models": [{"id": "m1"}, {"id": "m2"}],
    "temp_default": 0.7,
    "extra_fields": [],
}


@pytest.fixture(autouse=True)
def isolated_db(tmp_path, monkeypatch):
    """Give every test its own temporary SQLite database."""
    monkeypatch.setenv("SAGAAI_DATA_DIR", str(tmp_path))
    import storage.db as db_mod
    db_mod.reset_engine()
    import core.paths as paths_mod
    importlib.reload(paths_mod)
    importlib.reload(db_mod)
    yield
    db_mod.reset_engine()


def _render(service):
    """Render the providers block with one service and return the mock."""
    import ui.pages.settings as settings_mod

    with install_streamlit_mock() as mock_env:
        settings_mod.st = mock_env
        with patch.object(settings_mod, "get_services", return_value={"TestSvc": service}), \
                patch.object(settings_mod, "load_stored_config", return_value={}), \
                patch.object(settings_mod, "is_env_key_set_for_service", return_value=False), \
                patch.object(settings_mod, "has_key", return_value=False), \
                patch.object(settings_mod, "save_config", return_value=True):
            settings_mod._render_api_keys("en")
    return mock_env


def _multiselect_call(mock_env, key):
    """Return the recorded multiselect call with *key*."""
    for name, _args, kwargs in mock_env.calls:
        if name == "multiselect" and kwargs.get("key") == key:
            return kwargs
    return None


def test_selector_offers_the_catalog_with_the_stored_default():
    """The multiselect lists every catalog model and starts from the stored list."""
    from core.services import save_orchestrator_ready_models

    save_orchestrator_ready_models({"TestSvc": ["m2"]})
    mock_env = _render(SAMPLE_SERVICE)

    call = _multiselect_call(mock_env, "ready_models_TestSvc")
    assert call is not None, "the ready-models selector was not rendered"
    assert call["options"] == ["m1", "m2"]
    assert call["default"] == ["m2"]
    # The widget carries a tooltip, not a bare label.
    assert call.get("help")


def test_save_persists_the_selected_models():
    """Saving the provider form writes the picked models, not the old list."""
    from core.services import get_orchestrator_ready_models, save_orchestrator_ready_models

    save_orchestrator_ready_models({"TestSvc": ["m1"]})
    import ui.pages.settings as settings_mod

    with install_streamlit_mock() as mock_env:
        settings_mod.st = mock_env
        # The user unticked m1 and ticked m2 before pressing Save.
        mock_env.session_state["ready_models_TestSvc"] = ["m2"]
        mock_env.click("settings_save_TestSvc")
        with patch.object(settings_mod, "get_services", return_value={"TestSvc": SAMPLE_SERVICE}), \
                patch.object(settings_mod, "load_stored_config", return_value={}), \
                patch.object(settings_mod, "is_env_key_set_for_service", return_value=False), \
                patch.object(settings_mod, "has_key", return_value=False), \
                patch.object(settings_mod, "save_config", return_value=True):
            settings_mod._render_api_keys("en")

    assert get_orchestrator_ready_models()["TestSvc"] == ["m2"]


def test_unticking_every_model_persists_an_empty_entry():
    """A provider that had an entry keeps it empty instead of vanishing."""
    from core.services import (
        get_orchestrator_ready_models,
        has_ready_models_for,
        save_orchestrator_ready_models,
    )

    save_orchestrator_ready_models({"TestSvc": ["m1", "m2"]})
    import ui.pages.settings as settings_mod

    with install_streamlit_mock() as mock_env:
        settings_mod.st = mock_env
        mock_env.session_state["ready_models_TestSvc"] = []
        mock_env.click("settings_save_TestSvc")
        with patch.object(settings_mod, "get_services", return_value={"TestSvc": SAMPLE_SERVICE}), \
                patch.object(settings_mod, "load_stored_config", return_value={}), \
                patch.object(settings_mod, "is_env_key_set_for_service", return_value=False), \
                patch.object(settings_mod, "has_key", return_value=False), \
                patch.object(settings_mod, "save_config", return_value=True):
            settings_mod._render_api_keys("en")

    stored = get_orchestrator_ready_models()
    assert stored["TestSvc"] == []
    assert has_ready_models_for("TestSvc", stored) is True


def test_reset_returns_the_bundled_list():
    """Reset restores the bundled models of that provider."""
    from core.services import get_orchestrator_ready_models, save_orchestrator_ready_models

    save_orchestrator_ready_models({"DeepSeek": []})
    import ui.pages.settings as settings_mod

    settings_mod._reset_ready_models("DeepSeek")
    assert get_orchestrator_ready_models()["DeepSeek"] == ["deepseek-flash", "deepseek-v4-pro"]


def test_reset_of_an_unconfigured_provider_drops_its_entry():
    """A provider without bundled defaults simply loses its entry."""
    from core.services import get_orchestrator_ready_models, save_orchestrator_ready_models

    save_orchestrator_ready_models({"TestSvc": ["m1"], "DeepSeek": ["deepseek-flash"]})
    import ui.pages.settings as settings_mod

    settings_mod._reset_ready_models("TestSvc")
    stored = get_orchestrator_ready_models()
    assert "TestSvc" not in stored
    # The unrelated provider keeps its own entry.
    assert stored["DeepSeek"] == ["deepseek-flash"]
