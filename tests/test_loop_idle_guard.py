'''Guards against a model that answers with a bare loop marker.

GigaChat repeats the last empty ``{"loop_status": "continue"}`` from its
own history: the run then spends its whole step budget on turns that do
nothing and ends as ``stopped_max_steps``. The mirror case is a bare
``{"loop_status": "done"}`` with no work behind it, which the loop accepts
as a finished task and reports to the user as a success.

Both defects have the same shape - a turn that carries a marker and no
work - and both need a ceiling: the run must stop early with a cause the
user can act on instead of burning the budget or claiming success.
'''

import os
import sys

import pytest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if ROOT not in sys.path:
    sys.path.insert(0, ROOT)

import dev_agent.agent_loop as al  # noqa: E402


class _Dispatcher:
    '''Answer every tool call with a success, counting the calls.'''

    def __init__(self):
        self.calls = []

    def dispatch_json(self, call):
        self.calls.append(call)
        return {'ok': True, 'tool': call.get('tool')}

    def dispatch(self, tool, args):
        self.calls.append({'tool': tool, 'args': args})
        return {'ok': True, 'tool': tool}


def _skill():
    return {'text': 'system prompt', 'service': 'mock',
            'model': 'mock-model', 'temperature': 0.1}


def _sender(monkeypatch, responses):
    '''Install a scripted model call that replays *responses* in order.'''
    items = iter(responses)

    def _send(*args, **kwargs):
        try:
            return next(items)
        except StopIteration:
            return ''

    monkeypatch.setattr(al, 'send_request', _send)
    return _send


def _tool_call(path='a.py'):
    return '```json\n{"tool": "read_file", "args": {"path": "%s"}}\n```' % path


# -- the bare continue ------------------------------------------------------

def test_bare_continue_stops_before_burning_the_budget(monkeypatch):
    _sender(monkeypatch, ['{"loop_status": "continue"}'] * 20)
    result = al.run_agent_loop('task', _skill(), _Dispatcher(),
                               max_steps=20, auto_apply=True)
    assert result.status != 'stopped_max_steps'
    assert result.steps < 20


def test_bare_continue_reports_a_cause(monkeypatch):
    _sender(monkeypatch, ['{"loop_status": "continue"}'] * 20)
    result = al.run_agent_loop('task', _skill(), _Dispatcher(),
                               max_steps=20, auto_apply=True)
    assert result.error_code or result.status in ('awaiting_user', 'error')


def test_empty_marker_variants_all_stop(monkeypatch):
    for marker in ('{\n  "loop_status": "continue"\n}',
                   '```json\n{"loop_status": "continue"}\n```',
                   'Продолжаю. {"loop_status": "continue"}'):
        _sender(monkeypatch, [marker] * 20)
        result = al.run_agent_loop('task', _skill(), _Dispatcher(),
                                   max_steps=20, auto_apply=True)
        assert result.status != 'stopped_max_steps', marker
        assert result.steps < 20, marker


# -- the bare done ----------------------------------------------------------

def test_bare_done_without_work_is_not_a_success(monkeypatch):
    _sender(monkeypatch, ['{"loop_status": "done"}'] * 10)
    result = al.run_agent_loop('task', _skill(), _Dispatcher(),
                               max_steps=10, auto_apply=True)
    assert result.status != 'done'


def test_bare_done_does_not_claim_a_report(monkeypatch):
    _sender(monkeypatch, ['{"loop_status": "done"}'] * 10)
    result = al.run_agent_loop('task', _skill(), _Dispatcher(),
                               max_steps=10, auto_apply=True)
    assert (result.text or '').strip() != '{"loop_status": "done"}'


# -- guards -----------------------------------------------------------------

def test_done_after_real_work_still_finishes(monkeypatch):
    dispatcher = _Dispatcher()
    _sender(monkeypatch, [
        _tool_call(),
        'Готово: файл прочитан, задача выполнена.\n{"loop_status": "done"}',
    ])
    result = al.run_agent_loop('task', _skill(), dispatcher,
                               max_steps=6, auto_apply=True)
    assert result.status == 'done'
    assert dispatcher.calls, 'the tool call must have been executed'


def test_continue_with_progress_is_not_treated_as_idle(monkeypatch):
    dispatcher = _Dispatcher()
    _sender(monkeypatch, [
        _tool_call('a.py'),
        'Step 1 completed, moving on.\n{"loop_status": "continue"}',
        _tool_call('b.py'),
        'Готово. Задача выполнена.\n{"loop_status": "done"}',
    ])
    result = al.run_agent_loop('task', _skill(), dispatcher,
                               max_steps=8, auto_apply=True)
    assert result.status == 'done'
    assert len(dispatcher.calls) == 2


def test_single_idle_turn_does_not_stop_a_working_run(monkeypatch):
    '''One empty marker between two real steps is tolerated.'''
    dispatcher = _Dispatcher()
    _sender(monkeypatch, [
        _tool_call('a.py'),
        '{"loop_status": "continue"}',
        _tool_call('b.py'),
        'Готово. Задача выполнена.\n{"loop_status": "done"}',
    ])
    result = al.run_agent_loop('task', _skill(), dispatcher,
                               max_steps=8, auto_apply=True)
    assert result.status == 'done'
    assert len(dispatcher.calls) == 2
