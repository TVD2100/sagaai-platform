# -*- coding: utf-8 -*-
"""tests/test_gigachat_cache_zone.py - the GigaChat flagship output limit.

The AI Studio catalog pins ``GigaChat-4-708B-A41B`` to a tenth of its
1M-token window, the rule every other model of the catalog follows. The limit
started at 24000 because the gateway used to drop the prefix cache once a
request reserved ``max_tokens >= 32768``; a live re-probe on 2026-11-30 found
that constraint gone - the cache held on 24/24 runs across 24000, 32768,
65536, 100000, 200000 and 384000, including runs with native tool schemas on
the prefix - so the catalog no longer trades output room for cache hits.

The provider still rejects an output limit above what the model can return,
so ``_clamp_max_tokens`` keeps taming a larger value saved in a config.
"""
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
SERVICE_PATHS = (
    "services/gigachat_ai_studio.json",
    "defaults/services/gigachat_ai_studio.json",
)
MODEL = "GigaChat-4-708B-A41B"
FLAGSHIP_MAX_TOKENS = 100000


def _svc(path):
    return json.loads((ROOT / path).read_text(encoding="utf-8"))


def test_flagship_max_tokens_follows_the_window_rule():
    """Both catalog copies declare a tenth of the flagship window."""
    for path in SERVICE_PATHS:
        svc = _svc(path)
        entry = next(m for m in (svc.get("models") or [])
                     if m.get("id") == MODEL)
        assert entry["max_tokens"] == FLAGSHIP_MAX_TOKENS, path
        assert entry["context_window"] // 10 == FLAGSHIP_MAX_TOKENS, path


def test_both_catalog_copies_stay_identical():
    """The two shipped copies never diverge."""
    first, second = (_svc(path) for path in SERVICE_PATHS)
    assert first == second


def test_clamp_tames_an_oversized_request():
    """A config value above the catalog limit is clamped to it; a lower
    explicit value passes through unchanged."""
    from core.api_payload import _clamp_max_tokens

    svc = _svc(SERVICE_PATHS[0])
    assert _clamp_max_tokens(384000, svc, MODEL) == FLAGSHIP_MAX_TOKENS
    assert _clamp_max_tokens(8192, svc, MODEL) == 8192

# SPDX-FileCopyrightText: 2026 SagaAI Platform, Deinekin T.V.
# SPDX-License-Identifier: PolyForm-Noncommercial-1.0.0
