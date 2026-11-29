# -*- coding: utf-8 -*-
"""A workspace switch must say what relative paths are now relative to.

The model keeps the path prefix it used before the switch and writes
``apps/chess/core.js`` while the project root is already ``.../apps/chess``.
The resolver now refuses to nest that echo, but a silent correction leaves the
model with a wrong picture of the project and it repeats the mistake; the
answer of the switch is the one place where the new base is stated plainly.
"""

# SPDX-FileCopyrightText: 2026 SagaAI Platform, Deinekin T.V.
# SPDX-License-Identifier: PolyForm-Noncommercial-1.0.0


def test_switch_answer_states_the_relative_base(monkeypatch, tmp_path):
    from dev_agent import workspace_tools as wt

    root = tmp_path / "apps" / "chess"
    monkeypatch.setattr(wt.config, "PROJECT_ROOT", tmp_path)
    monkeypatch.setattr(wt, "add_recent_workspace", lambda *a, **k: None,
                        raising=False)
    out = wt.set_workspace(str(root))
    assert out.get("ok") is True
    hint = str(out.get("path_hint") or "")
    assert hint, "the answer must explain the new relative base"
    assert str(root) in hint
