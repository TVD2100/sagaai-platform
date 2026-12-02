'''Native tool-call passthrough for text-protocol agents.

Some providers accept a function-tool request and answer with a real
``tool_calls`` payload instead of imitating the call in prose. That native
channel is the only reliable way to obtain a tool call from a model whose
chat template competes with a prose-format instruction.

A platform agent that parses tool calls from TEXT cannot simply enter the
platform function loop: the loop would execute the tools itself and the
agent's own cycle would never see them. The passthrough therefore stops
halfway - the tools go out on the wire, the returned calls are converted
back into fenced JSON markup, and the agent parses them exactly as if the
model had written them by hand.

Enablement is declared by the provider catalog (``native_tools_models``:
a list of model-name prefixes), so a new model joins by catalog data and
not by code.
'''
from __future__ import annotations

import json
import logging
import re
from typing import Any, Dict, Iterable, List, Optional

#: Catalog key that lists model-name prefixes accepting native tools.
NATIVE_TOOLS_KEY = 'native_tools_models'

log = logging.getLogger('core.api_native_tools')

#: Provider-side rule for a function name. A provider validates the WHOLE
#: ``tools`` array against it and rejects the request on a single bad entry,
#: so one malformed catalog name would break every turn of the agent. The
#: specs therefore drop such entries instead of sending them.
_TOOL_NAME_RE = re.compile(r'^[a-zA-Z0-9_-]{1,64}$')


def _valid_tool_name(name: Any) -> bool:
    '''Return True when *name* is acceptable as a provider function name.'''
    return bool(_TOOL_NAME_RE.match(str(name or '')))


def native_tools_enabled(service: Optional[dict], model: str) -> bool:
    '''Return True when *model* of *service* accepts native tool calls.

    The catalog declares prefixes rather than exact ids because providers
    version model names (``GigaChat-4-708B-A41B``, ``GigaChat/GigaChat-4-708B-A41``);
    a prefix covers the family without listing every build.  An empty or
    missing declaration means the provider stays on the text protocol.
    '''
    prefixes = (service or {}).get(NATIVE_TOOLS_KEY) or []
    if not isinstance(prefixes, (list, tuple)):
        return False
    name = str(model or '')
    if not name:
        return False
    return any(str(p) and name.startswith(str(p)) for p in prefixes)


def _parse_arguments(raw: Any) -> Dict[str, Any]:
    '''Return the argument mapping of one call.

    Providers send the arguments as a JSON string.  A malformed body is kept
    under ``_raw_arguments`` instead of being dropped: the tool call itself
    stays visible to the agent, which can then correct the call rather than
    silently lose it.
    '''
    if isinstance(raw, dict):
        return dict(raw)
    text = str(raw or '').strip()
    if not text:
        return {}
    try:
        parsed = json.loads(text)
    except (ValueError, TypeError):
        return {'_raw_arguments': text}
    return dict(parsed) if isinstance(parsed, dict) else {'value': parsed}


def _call_name(call: Any) -> str:
    '''Return the tool name of one call in either provider shape.'''
    if not isinstance(call, dict):
        return ''
    function = call.get('function')
    if isinstance(function, dict):
        name = function.get('name')
    else:
        name = call.get('name')
    return str(name or '').strip()


def _call_arguments(call: Any) -> Any:
    '''Return the raw arguments of one call in either provider shape.'''
    if not isinstance(call, dict):
        return {}
    function = call.get('function')
    if isinstance(function, dict):
        return function.get('arguments')
    return call.get('arguments')


def tool_calls_to_markup(tool_calls: Optional[Iterable[Any]]) -> str:
    '''Convert native ``tool_calls`` into the agent's fenced JSON markup.

    One fenced block per call, in the order the provider returned them, so
    the agent renders the same one-comment-plus-blocks message it produces
    itself.  An empty or unreadable list yields an empty string: the caller
    then treats the turn as a plain answer instead of inventing a call.
    '''
    blocks: List[str] = []
    for call in tool_calls or []:
        name = _call_name(call)
        if not name:
            continue
        payload = {'tool': name, 'args': _parse_arguments(_call_arguments(call))}
        body = json.dumps(payload, ensure_ascii=False)
        blocks.append('```json\n' + body + '\n```')
    return '\n\n'.join(blocks)


def merge_native_answer(text: str, tool_calls: Optional[Iterable[Any]]) -> str:
    '''Return the answer text with the native calls appended as markup.

    A provider may answer with prose AND calls in one turn (for example a
    short note followed by two parallel calls).  Both parts must survive: the
    prose explains the step, the markup carries the work.
    '''
    markup = tool_calls_to_markup(tool_calls)
    base = str(text or '').rstrip()
    if not markup:
        return base
    if not base:
        return markup
    return base + '\n\n' + markup


def build_native_tool_specs(entries: Optional[Iterable[Any]],
                           args_map: Optional[Dict[str, Any]] = None) -> List[Dict[str, Any]]:
    '''Return provider-ready function specs for catalog *entries*.

    The orchestrator catalog describes tools by name and a one-line purpose.
    *args_map* optionally supplies the known argument names per tool: the
    required ones are marked as such, the optional ones stay free-form.  A
    tool without an entry keeps a permissive object schema, which the agent
    validates itself - a provider rejects valid calls against an over-strict
    schema for tools it does not know.
    '''
    specs: List[Dict[str, Any]] = []
    known = args_map if isinstance(args_map, dict) else {}
    dropped: List[str] = []
    for entry in entries or []:
        if not isinstance(entry, dict):
            continue
        name = str(entry.get('name') or '').strip()
        if not name:
            continue
        if not _valid_tool_name(name):
            dropped.append(name)
            continue
        properties: Dict[str, Any] = {}
        required: List[str] = []
        spec = known.get(name)
        if isinstance(spec, dict):
            for arg in sorted(spec.get('required') or []):
                properties[str(arg)] = {'type': 'string'}
                required.append(str(arg))
            for arg in sorted(spec.get('optional') or []):
                properties.setdefault(str(arg), {'type': 'string'})
        parameters: Dict[str, Any] = {
            'type': 'object',
            'properties': properties,
            'additionalProperties': True,
        }
        if required:
            parameters['required'] = required
        specs.append({
            'type': 'function',
            'name': name,
            'description': str(entry.get('desc') or '').strip(),
            'parameters': parameters,
        })
    if dropped:
        log.warning(
            'Native tools: %d catalog name(s) dropped as invalid for the '
            'provider: %s', len(dropped), ', '.join(dropped[:5]),
        )
    return specs

# SPDX-FileCopyrightText: 2026 SagaAI Platform, Deinekin T.V.
# SPDX-License-Identifier: PolyForm-Noncommercial-1.0.0
