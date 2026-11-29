# -*- coding: utf-8 -*-
"""tests/scenarios/test_empty_answer_scenarios.py - user-level scenarios.

Scenario 1: a model that never answers - the step stops and the feed shows
an explanatory error instead of silence.
Scenario 2: the retry brings a real answer back - no exhaustion notice.
Scenario 3: a tool-only step has no prose - the feed still keeps its message.
Scenario 4: an array of tool calls leaves no bracket residue in the chat.
"""
from __future__ import annotations

import json
import os
import sys

HERE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
PKG_ROOT = os.path.dirname(HERE)
if PKG_ROOT not in sys.path:
    sys.path.insert(0, PKG_ROOT)

from core.i18n import t  # noqa: E402
from tests._st_mock import install_streamlit_mock  # noqa: E402

_DONE = json.dumps({'loop_status': 'awaiting_user'})


class _FakeCore:
    """Minimal dispatcher core used by step_agent_loop."""

    def __init__(self):
        self._in_agent_loop = False

    def set_history(self, *a, **k):
        pass

    def set_send_request(self, *a, **k):
        pass


class _FakeDispatcher:
    """Dispatcher whose only active path is the LLM call."""

    def __init__(self):
        self.core = _FakeCore()

    def dispatch(self, tool, args):
        return {'ok': True, 'tool': tool, 'args': args}

    def dispatch_json(self, call):
        return {'ok': True, 'tool': call.get('tool', '')}


def _run_step(monkeypatch, responses):
    """Run one dialog step to a terminal phase; return (state, events)."""
    import dev_agent.agent_loop as loop

    calls = []

    def send(user_message, assistant, **kwargs):
        calls.append(dict(assistant))
        return responses[min(len(calls) - 1, len(responses) - 1)]

    monkeypatch.setattr(loop, 'send_request', send)
    state = loop.AgentLoopState(task='t', auto_apply=False)
    state.phase = 'calling_llm'
    state.user_message = 'продолжай'
    events = []
    for _ in range(10):
        state = loop.step_agent_loop(state, dispatcher=_FakeDispatcher(),
                                     lang='English', on_event=events.append)
        if state.phase in ('done', 'error'):
            break
    return state, events


def _render_feed(st, msg):
    """Render one stored assistant message the way the chat tab does."""
    # ui.* modules are dropped first: a page imported under an earlier
    # streamlit double keeps that double bound, so the render would bypass
    # the mock of the current test.
    for name in list(sys.modules):
        if name == 'ui' or name.startswith('ui.'):
            del sys.modules[name]
    from ui.pages import orchestrator as orch_page
    from ui.pages import orchestrator_shared

    # The shared layer keeps the facade it bound at import time; rebinding
    # makes the page render through this test's streamlit double.
    orchestrator_shared.bind_facade(orch_page)
    orch_page._render_history_message('slug', 'English', 1, msg, None, False)


def test_scenario_1_silent_step_becomes_a_visible_error(monkeypatch):
    """Given a model that never answers, when the step ends, then the feed
    explains it instead of showing nothing at all."""
    state, events = _run_step(monkeypatch, [''])

    assert state.phase in ('done', 'error'), state.phase
    notice = [e for e in events if e.get('type') == 'error']
    assert len(notice) == 1, events
    with install_streamlit_mock() as st:
        _render_feed(st, {'role': 'assistant', 'content': '', 'ts': '',
                          '_events': notice})

    errors = [c[1][0] for c in st.calls if c[0] == 'error']
    assert errors == [t('orch_empty_answer_exhausted', lang='English')], errors


def test_scenario_2_recovered_answer_keeps_the_dialog_going(monkeypatch):
    """Given a retry that brings text back, when the step ends, then no
    exhaustion notice appears at all."""
    state, events = _run_step(monkeypatch, ['', _DONE + 'Ответ после повтора.'])

    assert 'Ответ после повтора.' in (state.assistant_text or '')
    assert not [e for e in events if e.get('type') == 'error']


def test_scenario_3_tool_only_step_stays_in_the_feed():
    """Given a message with events but no prose, when it is rendered, then it
    keeps its place in the feed under the compact step caption."""
    with install_streamlit_mock() as st:
        _render_feed(st, {'role': 'assistant', 'content': '', 'ts': '',
                          '_events': [{'type': 'phase', 'phase': 'parsing'}]})

    captions = [c[1][0] for c in st.calls if c[0] == 'caption']
    assert captions, st.calls


def test_scenario_4_array_payload_leaves_no_bracket_residue():
    """Given prose followed by an array of tool calls, when the answer is
    rendered, then the prose survives and no brackets remain."""
    payload = ('```json\n[\n  {\n    "tool": "read_file",\n'
               '    "args": {"path": "a.py"}\n  }\n]\n```')
    with install_streamlit_mock():
        from ui.pages.orchestrator_text import _strip_tool_calls

        cleaned = _strip_tool_calls('Проверяю файл.\n\n' + payload)

    assert cleaned == 'Проверяю файл.'
    assert '[' not in cleaned and ']' not in cleaned

# SPDX-FileCopyrightText: 2026 SagaAI Platform, Deinekin T.V.
# SPDX-License-Identifier: PolyForm-Noncommercial-1.0.0
