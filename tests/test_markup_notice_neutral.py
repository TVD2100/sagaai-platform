# -*- coding: utf-8 -*-
"""Texts a model reads must not name the tolerated markup dialect.

A markup call is still executed, and the model still gets told to use fenced
JSON next time - but the reminder, the signature hint and the result key are
part of the contract the model reads. Naming the dialect there teaches it,
which is the opposite of what the reminder asks for.
"""

# SPDX-FileCopyrightText: 2026 SagaAI Platform, Deinekin T.V.
# SPDX-License-Identifier: PolyForm-Noncommercial-1.0.0

import re

from dev_agent.agent_loop import _DSML_STOP_NOTICE, _dsml_json_hint

_FORBIDDEN = re.compile(r"dsml|fallback", re.IGNORECASE)


def test_stop_notice_does_not_name_the_dialect():
    assert not _FORBIDDEN.search(_DSML_STOP_NOTICE), _DSML_STOP_NOTICE


def test_stop_notice_asks_for_json():
    lowered = _DSML_STOP_NOTICE.lower()
    assert "json" in lowered
    assert "use" in lowered or "emit" in lowered


def test_signature_hint_does_not_name_the_dialect():
    hint = _dsml_json_hint("read_file", "path")
    assert not _FORBIDDEN.search(hint), hint


def test_signature_hint_names_the_missing_parameters():
    hint = _dsml_json_hint("read_file", "path")
    assert "read_file" in hint
    assert "path" in hint


def test_signature_hint_shows_a_fenced_json_example():
    hint = _dsml_json_hint("read_file", "path")
    assert "```json" in hint
    assert '"tool": "read_file"' in hint


def test_invalid_markup_result_key_is_neutral():
    """The key travels into the tool result, so it is model-visible too."""
    source = (
        __import__("pathlib").Path(__file__).resolve().parent.parent
        / "dev_agent" / "loop" / "steps" / "executing.py"
    ).read_text(encoding="utf-8")
    assert "dsml_invalid" not in source
    assert "markup_invalid" in source
