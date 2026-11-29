"""
tests/test_apps_dir.py - the projects folder of a fresh installation.

A new installation used to have no apps/ folder: an agent asked to create a
project discovered the absence first and spent a step on it. The folder is now
created at startup together with a note that explains what it is for, and the
note is seeded only once so an edited copy survives every later start.
"""
import sys
from pathlib import Path

import pytest

PKG_ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(PKG_ROOT))

from core import paths  # noqa: E402


def _isolate(monkeypatch, tmp_path):
    """Point the module at a temporary installation and data folder."""
    base = tmp_path / "install"
    data = tmp_path / "data"
    base.mkdir()
    data.mkdir()
    monkeypatch.setattr(paths, "BASE_DIR", str(base))
    monkeypatch.setattr(paths, "DATA_DIR", str(data))
    monkeypatch.setattr(paths, "DEFAULTS_DIR", str(base / "defaults"))
    monkeypatch.setattr(paths, "APPS_DIR", str(base / "apps"))
    # The runtime folders are module constants bound at import time, so a
    # patched DATA_DIR alone would leave ensure_data_dirs writing to the real
    # installation. Rebinding them keeps the test off the working copy.
    for name, folder in (
        ("SYSTEM_PROMPTS_DIR", "system_prompts"),
        ("HISTORY_DIR", "history"),
        ("RAG_BASES_DIR", "rag_bases"),
        ("PERSONAL_DIR", "personal"),
        ("AGENTS_DATA_DIR", "agents_data"),
    ):
        monkeypatch.setattr(paths, name, str(data / folder))
    monkeypatch.setattr(paths, "LANGS_DIR", str(base / "langs"))
    monkeypatch.setattr(paths, "SERVICES_DIR", str(base / "services"))
    monkeypatch.setattr(
        paths, "APPS_NOTE_TEMPLATE",
        str(base / "defaults" / "apps" / paths.APPS_NOTE_NAME),
    )
    return base, data


def _seed_template(base, text="# apps\n\nPlace for projects.\n"):
    template = base / "defaults" / "apps" / paths.APPS_NOTE_NAME
    template.parent.mkdir(parents=True, exist_ok=True)
    template.write_text(text, encoding="utf-8")
    return template


def test_apps_dir_is_created_with_the_note(monkeypatch, tmp_path):
    base, _ = _isolate(monkeypatch, tmp_path)
    _seed_template(base)
    assert not (base / "apps").exists()

    assert paths.ensure_apps_dir() is True

    note = base / "apps" / paths.APPS_NOTE_NAME
    assert (base / "apps").is_dir()
    assert note.is_file()
    assert note.read_text(encoding="utf-8").startswith("# apps")


def test_note_is_seeded_once_and_an_edit_survives(monkeypatch, tmp_path):
    base, _ = _isolate(monkeypatch, tmp_path)
    _seed_template(base)
    paths.ensure_apps_dir()
    note = base / "apps" / paths.APPS_NOTE_NAME
    note.write_text("my own notes\n", encoding="utf-8")

    assert paths.ensure_apps_dir() is True

    assert note.read_text(encoding="utf-8") == "my own notes\n"


def test_note_appears_in_a_folder_that_already_has_projects(monkeypatch, tmp_path):
    """An installation that already created projects still gets the note."""
    base, _ = _isolate(monkeypatch, tmp_path)
    _seed_template(base)
    project = base / "apps" / "chess_ai"
    project.mkdir(parents=True)
    (project / "main.py").write_text("print(1)\n", encoding="utf-8")

    assert paths.ensure_apps_dir() is True

    assert (base / "apps" / paths.APPS_NOTE_NAME).is_file()
    assert (project / "main.py").read_text(encoding="utf-8") == "print(1)\n"


def test_missing_template_still_leaves_a_usable_folder(monkeypatch, tmp_path):
    base, _ = _isolate(monkeypatch, tmp_path)
    # No template written: the folder must still appear.
    assert paths.ensure_apps_dir() is True
    assert (base / "apps").is_dir()
    assert not (base / "apps" / paths.APPS_NOTE_NAME).exists()


def test_unwritable_install_does_not_raise(monkeypatch, tmp_path):
    base, _ = _isolate(monkeypatch, tmp_path)
    _seed_template(base)
    blocker = base / "apps"
    blocker.write_text("a file where the folder should be\n", encoding="utf-8")

    assert paths.ensure_apps_dir() is False


def test_apps_dir_ignores_the_data_folder(monkeypatch, tmp_path):
    """Projects live next to the code, so moving DATA_DIR must not move them."""
    base, data = _isolate(monkeypatch, tmp_path)
    _seed_template(base)

    paths.ensure_data_dirs()

    assert (base / "apps").is_dir()
    assert not (data / "apps").exists()
    assert (data / "history").is_dir()


def test_ensure_data_dirs_seeds_the_apps_folder(monkeypatch, tmp_path):
    base, _ = _isolate(monkeypatch, tmp_path)
    _seed_template(base)

    paths.ensure_data_dirs()
    paths.ensure_data_dirs()  # idempotent, as every startup rerun calls it

    assert (base / "apps" / paths.APPS_NOTE_NAME).is_file()


def test_install_apps_dir_matches_the_tool_contract(monkeypatch):
    """current_install()['apps_dir'] and APPS_DIR must name one folder."""
    from dev_agent import config
    from dev_agent.workspace_tools import current_install

    monkeypatch.setattr(config, "INSTALL_ROOT", Path(paths.BASE_DIR))

    reported = current_install()["apps_dir"]

    assert Path(reported).resolve() == Path(paths.APPS_DIR).resolve()


def test_shipped_template_is_documented_and_english():
    template = PKG_ROOT / "defaults" / "apps" / paths.APPS_NOTE_NAME
    assert template.is_file()
    text = template.read_text(encoding="utf-8")
    assert text.startswith("# apps/")
    # The note is for agents: it must name the tool that creates a project.
    assert "set_workspace" in text
    assert "apps_dir" in text
    # Russian prose never belongs in a note shipped for every installation.
    assert not any("\u0400" <= ch <= "\u04ff" for ch in text)


def _project_workspace(monkeypatch, tmp_path, install_has_apps: bool):
    """Point DevAgent at a project workspace and a separate install root."""
    from dev_agent import config

    proj = tmp_path / "proj"
    proj.mkdir()
    install = tmp_path / "install"
    install.mkdir()
    if install_has_apps:
        (install / "apps").mkdir()
    monkeypatch.setattr(config, "PROJECT_ROOT", proj)
    monkeypatch.setattr(config, "INSTALL_ROOT", install)
    monkeypatch.setattr(config, "PROJECT_MAP_FILE", proj / "PROJECT_MAP.md")
    monkeypatch.setattr(config, "BACKUPS_DIR", proj / "dev_agent" / "backups")
    monkeypatch.setattr(config, "WORKSPACE_DIR", proj / "dev_agent" / "workspace")
    monkeypatch.setattr(config, "CHANGELOG_FILE", proj / "CHANGELOG.md")
    monkeypatch.setattr(config, "PROTECTED_FILES", ())
    config.ensure_runtime_dirs()
    return proj, install


def test_list_files_hints_the_install_apps_dir(monkeypatch, tmp_path):
    """Outside the install a bare "apps" lookup must name the real folder.

    The workspace guard keeps every path inside the active project, so the
    folder is unreachable from there by construction. The error has to carry
    the next step (read it via current_install(), open it with set_workspace),
    otherwise the caller retries the same impossible path.
    """
    from dev_agent.tool_executor import ToolExecutor

    _, install = _project_workspace(monkeypatch, tmp_path, install_has_apps=True)

    res = ToolExecutor().list_files("apps")

    assert res["ok"] is False
    assert str(install / "apps") in res["error"]
    assert "apps_dir" in res["error"]
    assert "set_workspace" in res["error"]


def test_list_files_keeps_a_plain_error_for_other_missing_dirs(monkeypatch, tmp_path):
    """The hint is specific to apps/; every other path stays unadorned."""
    from dev_agent.tool_executor import ToolExecutor

    _project_workspace(monkeypatch, tmp_path, install_has_apps=True)

    res = ToolExecutor().list_files("no_such_folder")

    assert res["ok"] is False
    assert res["error"] == "Directory not found: no_such_folder"


if __name__ == "__main__":
    raise SystemExit(pytest.main([__file__, "-q"]))
# SPDX-FileCopyrightText: 2026 SagaAI Platform, Deinekin T.V.
# SPDX-License-Identifier: PolyForm-Noncommercial-1.0.0
