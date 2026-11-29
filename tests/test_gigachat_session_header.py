# -*- coding: utf-8 -*-
"""GigaChat AI Studio binds its prompt cache to a dialogue.

Without an identity header the provider picks a cache slot by content and
lets unrelated requests evict it, which shows up as a dialogue whose cached
share collapses to zero for no visible reason. The catalog declares the
header; the dialogue supplies the value.
"""

# SPDX-FileCopyrightText: 2026 SagaAI Platform, Deinekin T.V.
# SPDX-License-Identifier: PolyForm-Noncommercial-1.0.0

import json
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parent.parent

CATALOGS = [
    "services/gigachat_ai_studio.json",
    "defaults/services/gigachat_ai_studio.json",
]


@pytest.mark.parametrize("rel_path", CATALOGS)
def test_catalog_declares_the_session_header(rel_path):
    data = json.loads((ROOT / rel_path).read_text(encoding="utf-8"))
    declared = data.get("extra_headers") or {}
    assert declared.get("X-Session-ID") == "{session_id}"


@pytest.mark.parametrize("rel_path", CATALOGS)
def test_catalog_still_keeps_one_system_message(rel_path):
    """The cache header must not disturb the measured one-system rule."""
    data = json.loads((ROOT / rel_path).read_text(encoding="utf-8"))
    assert data.get("single_system_message")


def test_header_is_filled_from_the_dialogue():
    from core.api_chat import extra_headers_for

    data = json.loads((ROOT / CATALOGS[0]).read_text(encoding="utf-8"))
    headers = extra_headers_for(data, "thread-42")
    assert headers == {"X-Session-ID": "thread-42"}


def test_header_is_dropped_without_a_dialogue():
    from core.api_chat import extra_headers_for

    data = json.loads((ROOT / CATALOGS[0]).read_text(encoding="utf-8"))
    assert extra_headers_for(data, "") == {}
