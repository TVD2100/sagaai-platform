# -*- coding: utf-8 -*-
"""A relative path must not repeat the root it is already relative to.

After a switch to ``.../apps/chess`` the model keeps writing
``apps/chess/core.js`` - the prefix it used while the workspace was the
install root. Joining that with the new root produced
``.../apps/chess/apps/chess/core.js``: the files landed in a nested copy of
the project, the next read of the intended path failed, and the recovery
moved files around until some were lost.

A relative path that starts with the trailing part of the project root is an
echo of the root, not a directory below it, so the resolver drops the echo
instead of nesting it. The caller is told the path was reinterpreted.
"""

# SPDX-FileCopyrightText: 2026 SagaAI Platform, Deinekin T.V.
# SPDX-License-Identifier: PolyForm-Noncommercial-1.0.0

import pytest

from dev_agent import config


def test_echoed_root_is_not_nested(monkeypatch, tmp_path):
    root = tmp_path / "apps" / "chess"
    root.mkdir(parents=True)
    monkeypatch.setattr(config, "PROJECT_ROOT", root)
    monkeypatch.setattr(config, "MEMORY_ROOT", None)
    rel = config.to_project_relative("apps/chess/core.js")
    assert rel == "core.js"


def test_plain_relative_path_is_untouched(monkeypatch, tmp_path):
    root = tmp_path / "apps" / "chess"
    root.mkdir(parents=True)
    monkeypatch.setattr(config, "PROJECT_ROOT", root)
    monkeypatch.setattr(config, "MEMORY_ROOT", None)
    assert config.to_project_relative("core.js") == "core.js"
    assert config.to_project_relative("src/engine.js") == "src/engine.js"


def test_a_real_subfolder_named_like_the_root_still_works(monkeypatch, tmp_path):
    """Only a FULL echo of the root is dropped, not the first segment."""
    root = tmp_path / "apps" / "chess"
    (root / "apps").mkdir(parents=True)
    monkeypatch.setattr(config, "PROJECT_ROOT", root)
    monkeypatch.setattr(config, "MEMORY_ROOT", None)
    assert config.to_project_relative("apps/notes.md") == "apps/notes.md"


def test_absolute_path_is_unchanged(monkeypatch, tmp_path):
    root = tmp_path / "apps" / "chess"
    (root / "src").mkdir(parents=True)
    monkeypatch.setattr(config, "PROJECT_ROOT", root)
    monkeypatch.setattr(config, "MEMORY_ROOT", None)
    assert config.to_project_relative(str(root / "src" / "a.js")) == "src/a.js"


def test_echo_reports_the_reinterpretation(monkeypatch, tmp_path):
    """A silent rewrite hides a mistake the model has to learn about."""
    root = tmp_path / "apps" / "chess"
    root.mkdir(parents=True)
    monkeypatch.setattr(config, "PROJECT_ROOT", root)
    monkeypatch.setattr(config, "MEMORY_ROOT", None)
    notes = []
    monkeypatch.setattr(config, "_record_path_note", notes.append, raising=False)
    config.to_project_relative("apps/chess/core.js")
    assert notes and "apps/chess" in notes[0]


def test_tool_answer_carries_the_note_about_the_echo(monkeypatch, tmp_path):
    """The correction reaches the model instead of staying in the resolver."""
    from dev_agent.loop.results import _with_path_notes

    root = tmp_path / "apps" / "chess"
    root.mkdir(parents=True)
    monkeypatch.setattr(config, "PROJECT_ROOT", root)
    monkeypatch.setattr(config, "MEMORY_ROOT", None)
    config.pop_path_notes()
    config.to_project_relative("apps/chess/core.js")
    out = _with_path_notes({"ok": True})
    assert out["ok"] is True
    assert "core.js" in out["path_note"]
    assert config.pop_path_notes() == []


def test_clean_call_adds_no_note(monkeypatch, tmp_path):
    from dev_agent.loop.results import _with_path_notes

    root = tmp_path / "apps" / "chess"
    root.mkdir(parents=True)
    monkeypatch.setattr(config, "PROJECT_ROOT", root)
    monkeypatch.setattr(config, "MEMORY_ROOT", None)
    config.pop_path_notes()
    out = _with_path_notes({"ok": True})
    assert "path_note" not in out


@pytest.mark.parametrize("suffix", ["apps/chess", "apps/chess/", "./apps/chess/"])
def test_echo_forms_are_recognised(monkeypatch, tmp_path, suffix):
    root = tmp_path / "apps" / "chess"
    root.mkdir(parents=True)
    monkeypatch.setattr(config, "PROJECT_ROOT", root)
    monkeypatch.setattr(config, "MEMORY_ROOT", None)
    assert config.to_project_relative(suffix + "/core.js") == "core.js"
