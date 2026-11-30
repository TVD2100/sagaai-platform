# -*- coding: utf-8 -*-
"""Scenario: a hidden provider keeps working where it matters, not where it must not.

The catalog quarantines a provider with ``hidden: true``: its key form and its
transport stay reachable, but the service never appears in the pickers that
make NEW assignments. The scenarios below walk the three user-facing paths of
that contract through public entry points.
"""

# SPDX-FileCopyrightText: 2026 SagaAI Platform, Deinekin T.V.
# SPDX-License-Identifier: PolyForm-Noncommercial-1.0.0

import json
from pathlib import Path

from tests._st_mock import StopRerun, install_streamlit_mock

ROOT = Path(__file__).resolve().parent.parent.parent
CATALOG_PATH = ROOT / "services" / "gigachat_ai_studio.json"
DEFAULT_PATH = ROOT / "defaults" / "services" / "gigachat_ai_studio.json"

HIDDEN = {
    "name": "gigachat_ai_studio",
    "hidden": True,
    "config_key": "HIDDEN_KEY",
    "base_url": "https://mock",
    "auth_type": "bearer",
    "models": [{"id": "g1"}],
}
OPEN = {
    "name": "Cloud",
    "config_key": "OPEN_KEY",
    "base_url": "https://mock",
    "auth_type": "bearer",
    "models": [{"id": "c1"}],
}
REGISTRY = {"gigachat_ai_studio": HIDDEN, "Cloud": OPEN}


# ── given ────────────────────────────────────────────────────────────────────


def _assistant(service="gigachat_ai_studio"):
    return {"service": service, "model": "g1", "temperature": 0.5,
            "text": "prompt", "max_tokens": 100}


def _render_key_forms(st_mock):
    """Render the settings provider forms; ui modules import under the mock."""
    import sys
    for name in list(sys.modules):
        if name == "ui" or name.startswith("ui."):
            sys.modules.pop(name, None)
    from unittest.mock import patch
    st_mock.session_state.clear()
    with patch("core.i18n.t", side_effect=lambda key, *a, **kw: key):
        try:
            from ui.pages.settings import _render_api_keys
            _render_api_keys("en")
        except StopRerun:
            pass


# ── 1. an assigned hidden provider still solves the request ──────────────────


def test_assigned_hidden_provider_resolves(monkeypatch):
    """Given a helper assigned to the quarantined provider, when a request is
    sent, then the full registry resolves it - the pickers are the only
    walled path."""
    import core.api_layer as api
    monkeypatch.setattr(api, "load_config", lambda: {"HIDDEN_KEY": "k"})
    monkeypatch.setattr(api, "get_services", lambda: REGISTRY)
    cfg, services, name, svc = api._resolve_chat_service(_assistant())
    assert name == "gigachat_ai_studio"
    assert svc["hidden"] is True


def test_unassigned_hidden_provider_still_raises(monkeypatch):
    """Given a helper that names an unregistered provider, when a request is
    sent, then the resolution still raises ServiceNotFound - the flag must
    not turn a missing service into a hidden-but-resolvable one."""
    import pytest

    import core.api_layer as api
    monkeypatch.setattr(api, "load_config", lambda: {})
    monkeypatch.setattr(api, "get_services", lambda: REGISTRY)
    with pytest.raises(api.ServiceNotFoundError):
        api._resolve_chat_service(_assistant(service="ghost"))


# ── 2. the key form keeps managing the quarantined provider ──────────────────


def test_hidden_provider_key_form_still_renders():
    """Given the provider is quarantined, when the settings page renders, then
    its key form still exists - maintenance needs the key field."""
    from unittest.mock import patch
    with install_streamlit_mock() as st_mock:
        st_mock.session_state.clear()
        st_mock.session_state["ui_lang"] = "en"
        with patch("ui.pages.settings.get_services", return_value={
                "Cloud": OPEN, "gigachat_ai_studio": HIDDEN}), \
             patch("ui.pages.settings.load_stored_config", return_value={}), \
             patch("ui.pages.settings.env_key_fields_for_service",
                   return_value=("config_key",)), \
             patch("ui.pages.settings.env_key_name_for_service",
                   return_value=""), \
             patch("ui.pages.settings.has_key", return_value=True), \
             patch("ui.pages.settings.is_env_key_set_for_service",
                   return_value=False):
            _render_key_forms(st_mock)

    form_names = {c[2].get("key") for c in st_mock.calls
                  if c[0] == "form"}
    assert "settings_form_gigachat_ai_studio" in form_names
    assert "settings_form_Cloud" in form_names


# ── 3. the catalog and its defaults copy carry the same flag ─────────────────


def test_catalog_and_copy_agree_on_the_hidden_flag():
    """Given the platform ships two catalog copies, when either is installed,
    then both carry the same visibility state - a half-synced copy would show
    the owner a different provider list depending on which copy won the merge.

    The AI Studio provider is offered again, so today that shared state is
    "visible"; the check is on the agreement, which is what a copy mismatch
    would break.
    """
    states = []
    for path in (CATALOG_PATH, DEFAULT_PATH):
        catalog = json.loads(path.read_text(encoding="utf-8"))
        states.append(catalog.get("hidden"))
        assert catalog.get("label") == "GigaChat AI Studio", path
    assert states[0] == states[1], "catalog copies disagree on the hidden flag"
    assert not any(states), "the provider is offered again"


def test_hidden_provider_still_offers_a_complete_transport():
    """Quarantine is about visibility, not amputation: the hidden catalog
    must keep every field the transport needs."""
    catalog = json.loads(CATALOG_PATH.read_text(encoding="utf-8"))
    assert catalog["base_url"].startswith("https://")
    assert catalog["auth_type"] == "bearer"
    assert catalog["models"]
    assert catalog["config_key"]
