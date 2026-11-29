# -*- coding: utf-8 -*-
"""tests/test_orchestrator_ready_models_ui.py - the filtered model pickers.

An orchestrator is assigned a main model and a web-search model. Both pickers
read the orchestrator-ready list of the provider (``core.services``): a
provider with an entry offers only its measured models, a provider without
one keeps its whole catalog. The optional capabilities (vision, image,
fetch) are NOT filtered - they run their own request shape.

Scenario shape: GIVEN a provider with a ready entry, WHEN the Models tab
renders, THEN the pickers offer only the listed models and a saved model that
is declared but not listed raises the advisory warning. An entry emptied on
the providers page leaves the picker empty and explains why.
"""
from __future__ import annotations

import importlib
import sys
from pathlib import Path
from unittest.mock import patch

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from tests._st_mock import StopRerun, install_streamlit_mock  # noqa: E402

SLUG = "myorch"

READY_SERVICE = {
    "auth_type": "bearer",
    "base_url": "https://mock",
    "config_key": "k",
    "models": [{"id": "m1"}, {"id": "m2"}, {"id": "m3"}],
    "temp_min": 0, "temp_max": 1, "temp_step": 0.1,
    "tools_options": [{"key": "web_search"}],
    "max_tokens_default": 65536,
    "vision_models": [{"id": "vm1"}, {"id": "vm2"}],
}

OPEN_SERVICE = {
    "auth_type": "bearer",
    "base_url": "https://mock",
    "config_key": "k2",
    "models": [{"id": "o1"}, {"id": "o2"}],
    "temp_min": 0, "temp_max": 1, "temp_step": 0.1,
    "tools_options": [{"key": "web_search"}],
    "max_tokens_default": 65536,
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


def _drop_ui_modules():
    """Drop the ui package so the pages re-import under the active patches."""
    for name in list(sys.modules):
        if name == "ui" or name.startswith("ui."):
            sys.modules.pop(name, None)


def _render(cfg, services):
    """Render the Models tab once and return (widget kwargs by kind, mock)."""
    _drop_ui_modules()
    with install_streamlit_mock() as st_mock:
        st_mock.session_state.update(ui_lang="English")
        import ui.pages.orchestrator as orch_mod

        orch_mod.st = st_mock
        with patch.object(orch_mod, "t", lambda key, *a, **k: key), \
             patch.object(orch_mod, "get_orchestrator",
                          return_value={"config": dict(cfg), "prompt_text": ""}), \
             patch.object(orch_mod, "get_services", return_value=services), \
             patch.object(orch_mod, "get_web_search_config", return_value={"prompt": ""}), \
             patch.object(orch_mod, "save_orchestrator", return_value=True):
            try:
                orch_mod._render_models_settings(SLUG, "English")
            except StopRerun:
                pass
        boxes = {kwargs.get("key"): kwargs
                 for name, _args, kwargs in st_mock.calls if name == "selectbox"}
        return boxes, list(st_mock.warnings)


def test_main_model_picker_offers_only_ready_models():
    """GIVEN a ready entry, WHEN the tab renders, THEN only listed models appear."""
    from core.services import save_orchestrator_ready_models

    save_orchestrator_ready_models({"SvcReady": ["m2"]})
    cfg = {"strong_service": "SvcReady", "strong_model": "m1"}
    boxes, warnings = _render(cfg, {"SvcReady": READY_SERVICE})

    assert boxes["orch_set_strong_mdl_%s" % SLUG]["options"] == ["m2"]
    # m1 is declared by the catalog, only not measured: the advice differs
    # from "the model is gone".
    assert any("orch_model_not_ready" in str(w) for w in warnings)
    assert not any("orch_model_unavailable" in str(w) for w in warnings)


def test_search_model_picker_offers_only_ready_models():
    """The web-search model obeys the same list as the main model."""
    from core.services import save_orchestrator_ready_models

    save_orchestrator_ready_models({"SvcReady": ["m2", "m3"]})
    cfg = {"strong_service": "SvcReady", "strong_model": "m2",
           "search_service": "SvcReady", "search_model": "m3"}
    boxes, _warnings = _render(cfg, {"SvcReady": READY_SERVICE})

    assert boxes["orch_set_search_mdl_%s" % SLUG]["options"] == ["m2", "m3"]


def test_provider_without_entry_keeps_its_catalog():
    """A provider that was never configured offers every declared model."""
    from core.services import save_orchestrator_ready_models

    save_orchestrator_ready_models({"SvcReady": ["m2"]})
    cfg = {"strong_service": "SvcOpen", "strong_model": "o1"}
    boxes, warnings = _render(cfg, {"SvcOpen": OPEN_SERVICE})

    assert boxes["orch_set_strong_mdl_%s" % SLUG]["options"] == ["o1", "o2"]
    assert not warnings


def test_optional_capability_models_stay_unfiltered():
    """Vision keeps its whole catalog: the ready list guards the agent loop."""
    from core.services import save_orchestrator_ready_models

    save_orchestrator_ready_models({"SvcReady": ["m2"]})
    cfg = {"strong_service": "SvcReady", "strong_model": "m2",
           "vision_service": "SvcReady", "vision_model": "vm1"}
    boxes, _warnings = _render(cfg, {"SvcReady": READY_SERVICE})

    assert boxes["orch_set_vision_mdl_%s" % SLUG]["options"] == ["vm1", "vm2"]


def test_emptied_entry_explains_the_empty_picker():
    """GIVEN the owner removed every model, WHEN the tab renders, THEN it says so."""
    from core.services import save_orchestrator_ready_models

    save_orchestrator_ready_models({"SvcReady": []})
    cfg = {"strong_service": "SvcReady", "strong_model": ""}
    boxes, warnings = _render(cfg, {"SvcReady": READY_SERVICE})

    options = boxes["orch_set_strong_mdl_%s" % SLUG]["options"]
    assert "m1" not in options and "m2" not in options and "m3" not in options
    assert any("orch_no_ready_models" in str(w) for w in warnings)
