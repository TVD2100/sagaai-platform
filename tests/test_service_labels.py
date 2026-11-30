# -*- coding: utf-8 -*-
"""tests/test_service_labels.py - display names of the model providers.

A service catalog entry has two names with different jobs:

- ``name`` is the registry KEY. Orchestrator configs, environment variable
  names and the orchestrator-ready table refer to it, so it must stay stable
  and is never translated;
- ``label`` is the TITLE shown to the owner. It is optional, and a catalog
  without one renders exactly as before (the key itself).

``core.services.service_label`` is the single place that resolves the second
from the first. The suite pins the resolution order and the fall backs, and
the shipped catalogs that declare a title today.
"""
from __future__ import annotations

import json
import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

ROOT = Path(__file__).resolve().parent.parent


def _catalog(rel: str) -> dict:
    """Load one shipped service catalog relative to the project root."""
    return json.loads((ROOT / rel).read_text(encoding="utf-8"))


# ── resolution order ────────────────────────────────────────────────────────


def test_plain_string_label_is_returned_as_is():
    """A title declared as a plain string is shown verbatim."""
    from core.services import service_label

    svc = {"name": "gigachat_ai_studio", "label": "GigaChat AI Studio"}
    assert service_label("gigachat_ai_studio", svc) == "GigaChat AI Studio"


def test_mapping_label_follows_the_ui_language():
    """A translated title picks the caller's language."""
    from core.services import service_label

    svc = {"name": "YandexAI",
           "label": {"en": "Yandex AI Studio", "ru": "Яндекс AI Studio"}}
    assert service_label("YandexAI", svc, "ru") == "Яндекс AI Studio"
    assert service_label("YandexAI", svc, "en") == "Yandex AI Studio"


def test_mapping_label_falls_back_to_english():
    """A language the catalog does not translate falls back to English."""
    from core.services import service_label

    svc = {"label": {"en": "Yandex AI Studio", "ru": "Яндекс AI Studio"}}
    assert service_label("YandexAI", svc, "zh-CN") == "Yandex AI Studio"
    assert service_label("YandexAI", svc, "") == "Yandex AI Studio"


def test_blank_translation_falls_back_instead_of_showing_nothing():
    """An empty translation must not blank the title out."""
    from core.services import service_label

    svc = {"label": {"en": "Cloud", "ru": "   "}}
    assert service_label("Cloud", svc, "ru") == "Cloud"


# ── fall backs keep the UI unchanged ────────────────────────────────────────


def test_catalog_without_a_label_renders_the_registry_key():
    """A catalog that declares no title keeps showing its key."""
    from core.services import service_label

    assert service_label("Cloud", {"name": "Cloud"}) == "Cloud"
    assert service_label("DeepSeek", {}) == "DeepSeek"


def test_unusable_labels_fall_back_to_the_key():
    """Blank or non-text titles never reach the screen."""
    from core.services import service_label

    assert service_label("Cloud", {"label": "   "}) == "Cloud"
    assert service_label("Cloud", {"label": 42}) == "Cloud"
    assert service_label("Cloud", {"label": {}}) == "Cloud"


def test_missing_catalog_entry_returns_the_key():
    """An option that is not a registered service passes through unchanged.

    The orchestrator pickers prepend a translated "not assigned" option that
    is not a registry key; the formatter must render it as itself.
    """
    from core.services import service_label

    assert service_label("Not assigned", None) == "Not assigned"
    assert service_label("", None) == ""


def test_lookup_from_the_live_registry():
    """Without an explicit entry the helper reads the live registry."""
    from core.services import get_services, service_label

    for name, svc in get_services().items():
        declared = svc.get("label")
        if isinstance(declared, str) and declared.strip():
            assert service_label(name) == declared


# ── the shipped catalogs ────────────────────────────────────────────────────


@pytest.mark.parametrize("rel", ["services/gigachat_ai_studio.json",
                                 "defaults/services/gigachat_ai_studio.json"])
def test_gigachat_ai_studio_declares_its_title(rel):
    """The AI Studio catalog offers the provider under its product name."""
    catalog = _catalog(rel)
    assert catalog["name"] == "gigachat_ai_studio"
    assert catalog["label"] == "GigaChat AI Studio"
    assert not catalog.get("hidden")


@pytest.mark.parametrize("rel", ["services/yandex.json",
                                 "defaults/services/yandex.json"])
def test_yandex_declares_its_title(rel):
    """The Yandex catalog is titled without renaming its registry key.

    The key ``YandexAI`` is referred to by the embedding code and by saved
    configs, so only the title changed.
    """
    catalog = _catalog(rel)
    assert catalog["name"] == "YandexAI"
    assert catalog["label"] == "Yandex AI Studio"


def test_catalog_copies_agree_on_names():
    """A copy mismatch would show a different title depending on the merge."""
    for name in ("gigachat_ai_studio", "yandex", "cloud", "deepseek"):
        legacy = _catalog(f"services/{name}.json")
        default = _catalog(f"defaults/services/{name}.json")
        assert legacy.get("label") == default.get("label"), name
        assert legacy["name"] == default["name"], name


def test_registry_key_is_never_the_title_source():
    """The key stays an identifier even when a title is declared.

    Renaming the key would silently break saved orchestrator configs, the
    environment variable names derived from it and the ready-models table.
    """
    from core.services import get_services, service_label

    registry = get_services()
    assert "gigachat_ai_studio" in registry
    assert "YandexAI" in registry
    assert service_label("gigachat_ai_studio", registry["gigachat_ai_studio"]) != "gigachat_ai_studio"
    assert service_label("YandexAI", registry["YandexAI"]) != "YandexAI"


# ── the ready-models preset of the returned provider ────────────────────────


def test_gigachat_ai_studio_offers_an_orchestrator_ready_model():
    """The provider comes back with the model measured for the agent loop."""
    from core.services import DEFAULT_ORCHESTRATOR_READY_MODELS, default_orchestrator_ready_models

    preset = default_orchestrator_ready_models()
    assert preset["gigachat_ai_studio"] == ["GigaChat-4-708B-A41B"]
    # The bundled table is copied, never handed out by reference.
    preset["gigachat_ai_studio"].append("mutated")
    assert DEFAULT_ORCHESTRATOR_READY_MODELS["gigachat_ai_studio"] == [
        "GigaChat-4-708B-A41B"]


def test_ready_model_belongs_to_the_shipped_catalog():
    """The preset names a model the catalog really declares."""
    from core.services import orchestrator_model_ids

    catalog = _catalog("services/gigachat_ai_studio.json")
    ids = [m["id"] for m in catalog["models"]]
    assert "GigaChat-4-708B-A41B" in ids
    assert orchestrator_model_ids("gigachat_ai_studio", catalog) == [
        "GigaChat-4-708B-A41B"]


# SPDX-FileCopyrightText: 2026 SagaAI Platform, Deinekin T.V.
# SPDX-License-Identifier: PolyForm-Noncommercial-1.0.0
