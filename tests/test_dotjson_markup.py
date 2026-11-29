'''Argument recovery for the ``json``-prefixed markup dialect.

GigaChat's chat template writes the element name as ``jsonparameter`` and,
on the long prompt, as ``.jsonparameter`` with a leading dot. The invoke
itself is recognised (the opener still reads ``invoke name=...``), so the
turn looks successful while every argument is silently dropped: the tool
runs with empty arguments, and a ``read_file`` without a path is a lost
step rather than a visible format error.

These tests pin the argument recovery for both prefixes and guard the
classic ``parameter`` form against regressions.
'''

import os
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if ROOT not in sys.path:
    sys.path.insert(0, ROOT)

from dev_agent.loop.parse import parse_tool_calls  # noqa: E402

# -- the failing dialect ----------------------------------------------------

def test_json_prefixed_parameter_keeps_its_value():
    text = '<invoke name="read_file"><jsonparameter name="path">a.py</jsonparameter></invoke>'
    calls = parse_tool_calls(text)
    assert [c['tool'] for c in calls] == ['read_file']
    assert calls[0]['args'] == {'path': 'a.py'}


def test_dot_json_prefixed_parameter_keeps_its_value():
    text = '<.jsoninvoke name="read_file"><.jsonparameter name="path">a.py</.jsonparameter></.jsoninvoke>'
    calls = parse_tool_calls(text)
    assert [c['tool'] for c in calls] == ['read_file']
    assert calls[0]['args'] == {'path': 'a.py'}


def test_several_prefixed_parameters_are_all_kept():
    text = ('<.jsoninvoke name="search_in_files">'
            '<.jsonparameter name="query">def handler</.jsonparameter>'
            '<.jsonparameter name="subdir">core</.jsonparameter>'
            '</.jsoninvoke>')
    calls = parse_tool_calls(text)
    assert calls[0]['tool'] == 'search_in_files'
    assert calls[0]['args'] == {'query': 'def handler', 'subdir': 'core'}


def test_prefixed_parameters_inside_the_wrapper():
    text = ('<.jsontool_calls>'
            '<.jsoninvoke name="run_test"><.jsonparameter name="code">print(1)</.jsonparameter></.jsoninvoke>'
            '</.jsontool_calls>')
    calls = parse_tool_calls(text)
    assert [c['tool'] for c in calls] == ['run_test']
    assert calls[0]['args'] == {'code': 'print(1)'}


def test_two_prefixed_invokes_stay_separate():
    text = ('<.jsoninvoke name="read_file"><.jsonparameter name="path">a.py</.jsonparameter></.jsoninvoke>'
            '<.jsoninvoke name="list_files"><.jsonparameter name="subdir">tests</.jsonparameter></.jsoninvoke>')
    calls = parse_tool_calls(text)
    assert [c['tool'] for c in calls] == ['read_file', 'list_files']
    assert calls[0]['args'] == {'path': 'a.py'}
    assert calls[1]['args'] == {'subdir': 'tests'}


# -- guards -----------------------------------------------------------------

def test_classic_parameter_still_parses():
    text = '<invoke name="read_file"><parameter name="path">a.py</parameter></invoke>'
    calls = parse_tool_calls(text)
    assert calls[0]['args'] == {'path': 'a.py'}


def test_dot_json_wrapper_without_parameters_still_parses():
    text = '<.jsontool_calls><.jsoninvoke name="current_workspace"></.jsoninvoke></.jsontool_calls>'
    calls = parse_tool_calls(text)
    assert [c['tool'] for c in calls] == ['current_workspace']


def test_foreign_closing_tag_does_not_break_the_call():
    text = ('<invoke name="read_file"><parameter name="path">a.py</parameter>'
            '</invoke></minimax:tool_call>')
    calls = parse_tool_calls(text)
    assert calls[0]['args'] == {'path': 'a.py'}


def test_fenced_json_still_wins_over_markup():
    text = '```json\n{"tool": "read_file", "args": {"path": "b.py"}}\n```'
    calls = parse_tool_calls(text)
    assert calls[0]['args'] == {'path': 'b.py'}
