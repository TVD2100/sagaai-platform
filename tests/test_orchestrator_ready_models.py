# -*- coding: utf-8 -*-
"""tests/test_orchestrator_ready_models.py - the orchestrator-ready model list.

An orchestrator runs its own tool loop, and not every model survives that
loop: some imitate a call in prose, some lose the arguments, some repeat a
tool call after the result. The owner therefore maintains a per-provider list
of models an orchestrator may be assigned; the choices on the orchestrator
page come from that list.

Covered here:
  * the bundled defaults name exactly the measured models;
  * an absent stored value falls back to the defaults;
  * a stored value round-trips and tolerates junk entries;
  * a provider without an entry keeps its whole catalog, an entry with an
    empty list hides every model of that provider;
  * ``is_ready_model`` answers per (service, model) pair.
"""
from __future__ import annotations

import importlib
import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))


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


def test_defaults_list_the_measured_models():
    """The bundled list holds the DeepSeek models of three providers and GigaChat 4."""
    from core.services import default_orchestrator_ready_models

    defaults = default_orchestrator_ready_models()
    assert defaults["DeepSeek"] == ["deepseek-flash", "deepseek-v4-pro"]
    assert defaults["Cloud"] == [
        "deepseek-ai/DeepSeek-V4.1-Flash",
        "deepseek-ai/DeepSeek-V4-Pro",
        "GigaChat/GigaChat-4-708B-A41",
    ]
    assert defaults["YandexAI"] == ["deepseek-v4.1-flash", "deepseek-v4-flash"]
    assert defaults["gigachat_ai_studio"] == ["GigaChat-4-708B-A41B"]

    # The copy is independent: editing it must not rewrite the module constant.
    defaults["DeepSeek"].append("injected")
    assert "injected" not in default_orchestrator_ready_models()["DeepSeek"]


def test_absent_value_falls_back_to_defaults():
    """A fresh installation starts with the measured models."""
    from core.services import default_orchestrator_ready_models, get_orchestrator_ready_models

    assert get_orchestrator_ready_models() == default_orchestrator_ready_models()


def test_saved_mapping_round_trips():
    """Saved values come back, other config keys survive, junk entries are dropped."""
    from core.config import load_config, save_config
    from core.services import (
        ORCHESTRATOR_READY_MODELS_KEY,
        get_orchestrator_ready_models,
        save_orchestrator_ready_models,
    )
    save_config({"ui_lang": "English"})

    mapping = {
        "DeepSeek": ["deepseek-flash", "deepseek-flash", "  ", "extra-model"],
        "Cloud": [],
        "": ["orphan"],
        "Broken": "not-a-list",
    }
    assert save_orchestrator_ready_models(mapping) is True

    stored = get_orchestrator_ready_models()
    assert stored["DeepSeek"] == ["deepseek-flash", "extra-model"]
    assert stored["Cloud"] == []
    assert "" not in stored and "Broken" not in stored

    # The unrelated configuration value is untouched by the save.
    config = load_config()
    assert config["ui_lang"] == "English"
    assert ORCHESTRATOR_READY_MODELS_KEY in config


def test_reset_restores_the_bundled_defaults():
    """Resetting drops the stored value so the bundled list applies again."""
    from core.services import (
        ORCHESTRATOR_READY_MODELS_KEY,
        default_orchestrator_ready_models,
        get_orchestrator_ready_models,
        reset_orchestrator_ready_models,
        save_orchestrator_ready_models,
    )

    save_orchestrator_ready_models({"DeepSeek": []})
    assert get_orchestrator_ready_models()["DeepSeek"] == []

    assert reset_orchestrator_ready_models() is True
    assert get_orchestrator_ready_models() == default_orchestrator_ready_models()
    # A second reset is a no-op, not an error.
    assert reset_orchestrator_ready_models() is True

    from core.config import load_config
    assert ORCHESTRATOR_READY_MODELS_KEY not in load_config()


def test_provider_without_entry_keeps_its_catalog():
    """A provider that was never configured still offers every model it declares."""
    from core.services import orchestrator_model_ids

    svc = {"models": [{"id": "m1"}, {"id": "m2"}, "m3"]}
    mapping = {"Other": ["x"]}
    assert orchestrator_model_ids("Never", svc, mapping) == ["m1", "m2", "m3"]


def test_entry_limits_the_choice_to_its_models():
    """A configured provider offers only the listed, declared models."""
    from core.services import orchestrator_model_ids

    svc = {"models": [{"id": "ready-1"}, {"id": "raw-2"}]}
    # A listed id the catalog no longer declares is not offered either.
    mapping = {"Svc": ["ready-1", "removed-3"]}
    assert orchestrator_model_ids("Svc", svc, mapping) == ["ready-1"]


def test_empty_entry_hides_every_model():
    """An entry emptied by the owner hides the whole provider."""
    from core.services import has_ready_models_for, orchestrator_model_ids

    svc = {"models": [{"id": "m1"}]}
    mapping = {"Svc": []}
    assert has_ready_models_for("Svc", mapping) is True
    assert orchestrator_model_ids("Svc", svc, mapping) == []


def test_is_ready_model_answers_per_pair():
    """The per-pair answer drives the stale-selection warning."""
    from core.services import is_ready_model, ready_model_ids

    mapping = {"Svc": ["m1"], "Empty": []}
    assert is_ready_model("Svc", "m1", mapping) is True
    assert is_ready_model("Svc", "m2", mapping) is False
    assert is_ready_model("Empty", "anything", mapping) is False
    assert is_ready_model("Unknown", "m1", mapping) is False
    assert ready_model_ids("Svc", mapping) == ["m1"]
    assert ready_model_ids("Unknown", mapping) == []


def test_shipped_catalogs_cover_the_default_models():
    """Every default model must exist in the provider catalog it names."""
    from core.services import default_orchestrator_ready_models, get_services

    services = get_services()
    for service_name, models in default_orchestrator_ready_models().items():
        catalog = services.get(service_name)
        assert catalog, "the default list names an unknown service: %s" % service_name
        declared = {m.get("id") if isinstance(m, dict) else m
                    for m in catalog.get("models", []) or []}
        missing = [m for m in models if m not in declared]
        assert not missing, "%s: not in the catalog: %s" % (service_name, missing)
