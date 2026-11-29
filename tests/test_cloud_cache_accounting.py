# -*- coding: utf-8 -*-
'''Cloud.ru Foundation Models counts prompt_tokens EXCLUSIVE of the cached share.

The Cloud gateway reports only the part of the prompt that was paid for in
``prompt_tokens`` and the cached share separately in
``prompt_tokens_details.cached_tokens``: a live probe returned 6872 paid plus
49152 cached, adding up to the 56024-token prompt. Without the
``cache_exclusive_input`` catalog flag the transport kept the paid counter as
the whole input, so the cached share (about 88 percent) clamped to a full hit
on the chat token line from the second step of a dialog on.

The catalog declares the convention, ``report_chat_usage`` restores the full
prompt, and ONE formula stays valid everywhere: the cached share is cache / in.
'''

# SPDX-FileCopyrightText: 2026 SagaAI Platform, Deinekin T.V.
# SPDX-License-Identifier: PolyForm-Noncommercial-1.0.0

import json
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parent.parent

CLOUD_CATALOGS = [
    'services/cloud.json',
    'defaults/services/cloud.json',
]


def _usage(prompt_tokens, cached_tokens, completion_tokens=10):
    '''Return a provider usage body in the chat/completions shape.'''
    return {
        'usage': {
            'prompt_tokens': prompt_tokens,
            'completion_tokens': completion_tokens,
            'prompt_tokens_details': {'cached_tokens': cached_tokens},
        }
    }


def _report(data, service=None):
    '''Run report_chat_usage and return the single reported dict.'''
    from core.api_chat import report_chat_usage

    seen = []
    report_chat_usage(seen.append, data, [], 'answer', service=service)
    assert len(seen) == 1, seen
    return seen[0]


@pytest.mark.parametrize('rel_path', CLOUD_CATALOGS)
def test_cloud_catalog_declares_the_exclusive_convention(rel_path):
    '''Both Cloud catalog copies pin cache_exclusive_input to true.'''
    data = json.loads((ROOT / rel_path).read_text(encoding='utf-8'))
    assert data.get('cache_exclusive_input') is True


def test_cloud_service_name_resolves_to_its_catalog():
    '''A caller that knows only the service name 'Cloud' still gets the rule.'''
    token = _report(_usage(6872, 49152), 'Cloud')
    assert token['in'] == 56024
    assert token['cache'] == 49152


def test_cloud_share_is_below_one_hundred():
    '''The share that used to sit at the 100 percent clamp is now honest.'''
    from core.statistics import cache_pct

    token = _report(_usage(6872, 49152), 'Cloud')
    assert cache_pct(token['cache'], token['in']) == 88
