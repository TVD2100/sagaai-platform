# -*- coding: utf-8 -*-
"""tests/test_gigachat_cache_zone.py - the GigaChat flagship output limit
must stay inside the gateway's prefix-cache zone.

The AI Studio gateway stops reusing a stable prefix once the request reserves
a huge output: live probes showed hard zero cache at ``max_tokens >= 32768``
while 8192-24576 kept the cache (hits quantised to 8192 tokens). The
flagship's catalog entry is capped at 24000 - the measured top of the cache
zone with a margin - so ``_clamp_max_tokens`` tames any oversized config
value (a legacy ``strong_max_tokens`` of 100000 or 384000) without further
action, and a lower explicit value still passes through.
"""
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
SERVICE_PATHS = (
    "services/gigachat_ai_studio.json",
    "defaults/services/gigachat_ai_studio.json",
)
MODEL = "GigaChat-4-708B-A41B"
CACHE_ZONE_MAX_TOKENS = 24000


def _svc(path):
    return json.loads((ROOT / path).read_text(encoding="utf-8"))


def test_flagship_max_tokens_stays_inside_the_cache_zone():
    """Both catalog copies pin the flagship to the top of the cache zone."""
    for path in SERVICE_PATHS:
        svc = _svc(path)
        entry = next(m for m in (svc.get("models") or [])
                     if m.get("id") == MODEL)
        assert entry["max_tokens"] == CACHE_ZONE_MAX_TOKENS, path


def test_clamp_tames_an_oversized_request():
    """Any config value above the zone is clamped to the catalog limit."""
    from core.api_payload import _clamp_max_tokens

    svc = _svc(SERVICE_PATHS[0])
    assert _clamp_max_tokens(100000, svc, MODEL) == CACHE_ZONE_MAX_TOKENS
    assert _clamp_max_tokens(384000, svc, MODEL) == CACHE_ZONE_MAX_TOKENS
    assert _clamp_max_tokens(8192, svc, MODEL) == 8192

# SPDX-FileCopyrightText: 2026 SagaAI Platform, Deinekin T.V.
# SPDX-License-Identifier: PolyForm-Noncommercial-1.0.0
