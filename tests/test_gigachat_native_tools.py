'''Native tool-call passthrough for the GigaChat providers.

Both GigaChat catalogs answer a function-tool request with a real
``tool_calls`` payload, while the plain text protocol makes the model
imitate the call and lose the arguments. The platform therefore hands the
tools over on the wire without entering the platform function loop: the
DevAgent loop keeps parsing the answer as text, so the native calls come
back as fenced JSON markup.

These tests describe that contract. They fail until the passthrough exists.
'''

import json
import os

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


def _catalog(*parts):
    with open(os.path.join(ROOT, *parts), encoding='utf-8') as fh:
        return json.load(fh)


# -- catalogs ---------------------------------------------------------------

def test_ai_studio_declares_native_models():
    catalog = _catalog('services', 'gigachat_ai_studio.json')
    prefixes = catalog.get('native_tools_models') or []
    assert prefixes, 'the AI Studio catalog declares no native-tools models'
    models = [m if isinstance(m, str) else (m.get('id') or m.get('name') or '')
              for m in catalog.get('models') or []]
    uncovered = [m for m in models
                 if m and not any(str(m).startswith(str(p)) for p in prefixes)]
    assert not uncovered, 'models without a native-tools prefix: %s' % uncovered


def test_cloud_declares_native_models():
    catalog = _catalog('services', 'cloud.json')
    prefixes = catalog.get('native_tools_models') or []
    assert any(str(p).startswith('GigaChat/') for p in prefixes)
    assert any(str(p).startswith('ai-sage/GigaChat') for p in prefixes)
    models = [m if isinstance(m, str) else (m.get('id') or m.get('name') or '')
              for m in catalog.get('models') or []]
    giga = [m for m in models if 'GigaChat' in str(m)]
    uncovered = [m for m in giga
                 if not any(str(m).startswith(str(p)) for p in prefixes)]
    assert not uncovered, 'GigaChat models without a prefix: %s' % uncovered


def test_defaults_catalogs_match_services():
    for name in ('gigachat_ai_studio.json', 'cloud.json', 'deepseek.json', 'yandex.json'):
        services = _catalog('services', name)
        defaults = _catalog('defaults', 'services', name)
        assert services.get('native_tools_models') == defaults.get('native_tools_models')


def test_deepseek_catalog_declares_native_models():
    catalog = _catalog('services', 'deepseek.json')
    prefixes = catalog.get('native_tools_models') or []
    assert prefixes, 'the DeepSeek catalog declares no native-tools models'
    models = [m if isinstance(m, str) else (m.get('id') or m.get('name') or '')
              for m in catalog.get('models') or []]
    uncovered = [m for m in models
                 if m and not any(str(m).startswith(str(p)) for p in prefixes)]
    assert not uncovered, 'models without a native-tools prefix: %s' % uncovered


# -- enabling by model ------------------------------------------------------

def test_native_enabled_by_model_prefix():
    from core.api_native_tools import native_tools_enabled

    catalog = _catalog('services', 'gigachat_ai_studio.json')
    assert native_tools_enabled(catalog, 'GigaChat-4-708B-A41B') is True


def test_native_disabled_for_a_foreign_model():
    from core.api_native_tools import native_tools_enabled

    catalog = _catalog('services', 'gigachat_ai_studio.json')
    assert native_tools_enabled(catalog, 'some-other-model') is False
    assert native_tools_enabled({}, 'GigaChat-4-708B-A41B') is False


def test_cloud_model_matches_its_prefix():
    from core.api_native_tools import native_tools_enabled

    catalog = _catalog('services', 'cloud.json')
    assert native_tools_enabled(catalog, 'GigaChat/GigaChat-4-708B-A41') is True
    assert native_tools_enabled(catalog, 'openai/gpt-5.4') is False


# -- answer conversion ------------------------------------------------------

def test_single_tool_call_becomes_fenced_json():
    from core.api_native_tools import tool_calls_to_markup

    calls = [{'type': 'function', 'id': 'c1',
              'function': {'name': 'read_file',
                           'arguments': '{"path": "README.md"}'}}]
    markup = tool_calls_to_markup(calls)
    assert markup.count('```json') == 1
    assert '"tool": "read_file"' in markup
    assert '"path": "README.md"' in markup


def test_several_tool_calls_become_a_batch():
    from core.api_native_tools import tool_calls_to_markup

    calls = [
        {'type': 'function',
         'function': {'name': 'read_file', 'arguments': '{"path": "a.py"}'}},
        {'type': 'function',
         'function': {'name': 'list_files', 'arguments': '{"subdir": "tests"}'}},
    ]
    markup = tool_calls_to_markup(calls)
    assert markup.count('```json') == 2
    assert '"tool": "read_file"' in markup
    assert '"tool": "list_files"' in markup


def test_markup_parses_back_into_the_same_calls():
    from core.api_native_tools import tool_calls_to_markup
    from dev_agent.loop.parse import parse_tool_calls

    calls = [{'type': 'function',
              'function': {'name': 'run_test',
                           'arguments': '{"code": "print(1)"}'}}]
    parsed = parse_tool_calls(tool_calls_to_markup(calls))
    assert [c['tool'] for c in parsed] == ['run_test']
    assert parsed[0]['args']['code'] == 'print(1)'


def test_no_calls_give_empty_markup():
    from core.api_native_tools import tool_calls_to_markup

    assert tool_calls_to_markup([]) == ''
    assert tool_calls_to_markup(None) == ''


# -- the platform loop stays out of the way ---------------------------------

def test_passthrough_does_not_enter_the_platform_tool_loop():
    from core.api_layer import _resolve_tool_options

    assistant = {
        'tools': [{'type': 'function', 'name': 'read_file',
                   'description': 'Read a file',
                   'parameters': {'type': 'object'}}],
        'native_tools_passthrough': True,
    }
    resolved = _resolve_tool_options(assistant, 'bearer')
    assert resolved[2] is False


def test_plain_native_tools_still_use_the_platform_loop():
    from core.api_layer import _resolve_tool_options

    assistant = {
        'tools': [{'type': 'function', 'name': 'web_search',
                   'description': 'Search',
                   'parameters': {'type': 'object'}}],
    }
    resolved = _resolve_tool_options(assistant, 'bearer')
    assert resolved[2] is True
def test_cloud_only_gigachat_receives_tool_specs():
    '''Cloud.ru serves many families; only its GigaChat models get tools.'''
    from core.orchestrator_payload import native_tool_specs

    cloud = {'cloud': _catalog('services', 'cloud.json')}
    giga = native_tool_specs('dev_agent', 'cloud',
                             'GigaChat/GigaChat-4-708B-A41', lambda: cloud)
    sibling = native_tool_specs('dev_agent', 'cloud',
                                'ai-sage/GigaChat3.5-432B-A28B', lambda: cloud)
    other = native_tool_specs('dev_agent', 'cloud', 'openai/gpt-5.4',
                              lambda: cloud)
    assert giga, 'a Cloud.ru GigaChat model must receive tool specs'
    assert sibling, 'the ai-sage GigaChat family must receive tool specs'
    assert other == [], 'a non-GigaChat model of Cloud.ru must stay text-only'


def test_cloud_only_deepseek_receives_tool_specs():
    '''Cloud.ru serves many families; its DeepSeek models get tools as well.'''
    from core.orchestrator_payload import native_tool_specs

    cloud = {'cloud': _catalog('services', 'cloud.json')}
    getter = lambda: cloud  # noqa: E731 - a fixed catalog for the probe
    flash = native_tool_specs('dev_agent', 'cloud',
                              'deepseek-ai/DeepSeek-V4.1-Flash', getter)
    pro = native_tool_specs('dev_agent', 'cloud', 'deepseek-ai/DeepSeek-V4-Pro', getter)
    claude = native_tool_specs('dev_agent', 'cloud', 'anthropic/claude-opus-4.8', getter)
    gemini = native_tool_specs('dev_agent', 'cloud', 'google/gemini-2.5-pro', getter)
    assert flash, 'the DeepSeek flash model must receive tool specs'
    assert pro, 'the DeepSeek pro model must receive tool specs'
    assert claude == [], 'an Anthropic model of Cloud.ru must stay text-only'
    assert gemini == [], 'a Google model of Cloud.ru must stay text-only'


def test_yandex_only_deepseek_receives_tool_specs():
    '''Yandex AI Studio serves several families; only its DeepSeek ids get tools.'''
    from core.orchestrator_payload import native_tool_specs

    ya = {'YandexAI': _catalog('services', 'yandex.json')}
    getter = lambda: ya  # noqa: E731 - a fixed catalog for the probe
    for model in ('deepseek-v4.1-flash', 'deepseek-v4-flash'):
        assert native_tool_specs('dev_agent', 'YandexAI', model, getter), model
    for model in ('yandexgpt-5-pro', 'aliceai-llm', 'qwen3.6-35b-a3b'):
        assert native_tool_specs('dev_agent', 'YandexAI', model, getter) == [], model


def test_specs_carry_the_known_arguments():
    from core.api_native_tools import build_native_tool_specs
    from dev_agent.tool_catalog_data import WORKSPACE_TOOL_ARGS

    specs = build_native_tool_specs(
        [{'name': 'search_in_files', 'desc': 'Search the project'}],
        WORKSPACE_TOOL_ARGS)
    params = specs[0]['parameters']
    assert params['required'] == ['query']
    assert 'subdir' in params['properties']
    assert params['additionalProperties'] is True


def test_specs_fall_back_to_a_permissive_schema():
    from core.api_native_tools import build_native_tool_specs

    specs = build_native_tool_specs([{'name': 'some_custom_tool', 'desc': 'Custom'}], {})
    params = specs[0]['parameters']
    assert params['properties'] == {}
    assert 'required' not in params
    assert params['additionalProperties'] is True


def test_specs_drop_names_the_provider_would_reject():
    '''One invalid name rejects the whole tools array, so it must never ship.

    A provider validates every entry against ``^[a-zA-Z0-9_-]+$`` and answers
    HTTP 400 on a single offender - which would break every turn of the agent
    rather than the one tool that is malformed.  A dotted MCP server tool name
    (``mail.search_messages``) used to reach this point unsanitized.
    '''
    from core.api_native_tools import build_native_tool_specs

    entries = [
        {'name': 'read_file', 'desc': 'Valid'},
        {'name': 'mail.search_messages', 'desc': 'Dotted name'},
        {'name': 'with space', 'desc': 'Space'},
        {'name': 'x' * 65, 'desc': 'Too long'},
        {'name': '', 'desc': 'Empty'},
    ]
    specs = build_native_tool_specs(entries, {})
    assert [s['name'] for s in specs] == ['read_file']


def test_specs_name_pattern_matches_the_provider_rule():
    '''The guard and the provider rule must not drift apart.

    The provider rule has two parts - the character set and the 64-character
    limit - and a name must satisfy both.  The guard applies exactly the same
    rule, so it is written out here in full rather than approximated.
    '''
    import re

    from core.api_native_tools import _valid_tool_name

    provider = re.compile(r'^[a-zA-Z0-9_-]{1,64}$')
    accepted = ['a', 'A-1_b', 'x' * 64, 'ghr_read_file', 'mcp__7ecc48cb__mail_search_messages']
    rejected = ['a.b', 'a b', '', 'x' * 65, 'кириллица', 'a/b']
    for name in accepted:
        assert _valid_tool_name(name), name
        assert provider.match(name), name
    for name in rejected:
        assert not _valid_tool_name(name), name
        assert not provider.match(name), name
