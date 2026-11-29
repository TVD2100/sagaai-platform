# -*- coding: utf-8 -*-
'''GigaChat AI Studio counts prompt_tokens EXCLUSIVE of the cached share.

The provider reports the cached part of the prompt in its own counter: the
non-cached part plus the cached part add up to the whole prompt. Every other
catalogued provider folds the cached tokens INTO prompt_tokens. Dividing the
cache by the exclusive counter produced a share above 100 percent, clamped
back to 100, so the chat token line and the statistics page claimed a full
cache hit where a third of the prompt was paid again.

The service catalog declares the convention and the transport normalises it,
so ONE formula stays valid everywhere: the cached share is cache / in.
'''

# SPDX-FileCopyrightText: 2026 SagaAI Platform, Deinekin T.V.
# SPDX-License-Identifier: PolyForm-Noncommercial-1.0.0

import json
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parent.parent

CATALOGS = [
    'services/gigachat_ai_studio.json',
    'defaults/services/gigachat_ai_studio.json',
]

EXCLUSIVE = {'cache_exclusive_input': True}
INCLUSIVE = {'cache_exclusive_input': False}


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


# --- the exclusive convention -------------------------------------------


def test_exclusive_input_is_summed_into_the_full_prompt():
    '''GigaChat: 9499 paid + 32768 cached is a 42267-token prompt.'''
    token = _report(_usage(9499, 32768), EXCLUSIVE)
    assert token['in'] == 42267
    assert token['cache'] == 32768


def test_exclusive_share_is_below_one_hundred():
    '''The share that used to clamp at 100 percent is now honest.'''
    from core.statistics import cache_pct

    token = _report(_usage(9499, 32768), EXCLUSIVE)
    assert cache_pct(token['cache'], token['in']) == 78


def test_exclusive_without_any_cache_is_unchanged():
    token = _report(_usage(32298, 0), EXCLUSIVE)
    assert token['in'] == 32298
    assert token['cache'] == 0


# --- the inclusive convention stays untouched ---------------------------


def test_inclusive_provider_is_not_summed():
    '''DeepSeek and the other inclusive providers fold the cache in.'''
    token = _report(_usage(180, 110), INCLUSIVE)
    assert token['in'] == 180
    assert token['cache'] == 110


def test_missing_flag_means_the_inclusive_convention():
    '''A catalog that says nothing keeps the historical behaviour.'''
    token = _report(_usage(180, 110), {'name': 'other'})
    assert token['in'] == 180


def test_no_service_keeps_the_inclusive_convention():
    token = _report(_usage(180, 110))
    assert token['in'] == 180


def test_output_tokens_are_reported_as_sent():
    token = _report(_usage(100, 50, completion_tokens=7), EXCLUSIVE)
    assert token['out'] == 7


# --- the catalog decides ------------------------------------------------


@pytest.mark.parametrize('rel_path', CATALOGS)
def test_gigachat_catalog_declares_the_exclusive_convention(rel_path):
    data = json.loads((ROOT / rel_path).read_text(encoding='utf-8'))
    assert data.get('cache_exclusive_input') is True


@pytest.mark.parametrize('rel_path', ['services/deepseek.json',
                                      'defaults/services/deepseek.json'])
def test_other_catalogs_do_not_claim_the_convention(rel_path):
    data = json.loads((ROOT / rel_path).read_text(encoding='utf-8'))
    assert data.get('cache_exclusive_input') is not True


def test_service_name_resolves_to_its_catalog():
    '''A caller that knows only the service name still gets the rule.'''
    token = _report(_usage(9499, 32768), 'gigachat_ai_studio')
    assert token['in'] == 42267
