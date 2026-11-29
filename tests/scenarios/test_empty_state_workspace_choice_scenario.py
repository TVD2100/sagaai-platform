# -*- coding: utf-8 -*-
"""tests/scenarios/test_empty_state_workspace_choice_scenario.py - user-level
scenario of choosing a working folder in a brand-new dialog.

Scenario (given -> when -> then), walked through the public dispatcher the
chat uses (``dev_agent.universal_agent.UniversalDevAgent.dispatch``):

  Given a fresh dialog in the empty state (no folder chosen) whose agent has
        just read ``current_workspace`` and seen a ``root``,
  when  the agent selects that reported path - the empty-state placeholder -
        and, on the refusal, selects the folder of the new project instead,
  then  the placeholder is refused with an actionable error (so the pair
        "select -> blocked" cannot repeat), the project folder is created by
        the selection itself, and the dialog can immediately work on files.

A second scenario checks the neighbouring defect that fed the same loop: a
new project's folder cannot be created by a child process in the empty state,
so the folder must come from the selection.
"""
import importlib
import os
import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parent.parent.parent))

from dev_agent import config  # noqa: E402
from dev_agent import workspace_binding as wb  # noqa: E402
from dev_agent.tool_executor import workspace_guard_error  # noqa: E402
from dev_agent.universal_agent import UniversalDevAgent  # noqa: E402


@pytest.fixture(autouse=True)
def isolated_db(tmp_path, monkeypatch):
    """Own temp data dir: workspace-history writes never hit the real DB."""
    monkeypatch.setenv("SAGAAI_DATA_DIR", str(tmp_path))
    import storage.db as db_mod
    db_mod.reset_engine()
    import core.paths as paths_mod
    importlib.reload(paths_mod)
    importlib.reload(db_mod)
    yield
    db_mod.reset_engine()


@pytest.fixture(autouse=True)
def clean_config_state():
    """Save/restore the process-global config and the binding registry."""
    state = config.snapshot_state()
    with wb.sync_lock():
        old_registry = dict(wb._REGISTRY)
        wb._REGISTRY.clear()
    yield
    config.restore_state(state)
    with wb.sync_lock():
        wb._REGISTRY.clear()
        wb._REGISTRY.update(old_registry)


@pytest.fixture
def fresh_dialog(tmp_path, monkeypatch):
    """A brand-new dialog: the empty state on a temporary neutral root."""
    neutral = (tmp_path / "neutral").resolve()
    neutral.mkdir(parents=True, exist_ok=True)
    monkeypatch.setattr(config, "NEUTRAL_ROOT", neutral)
    config.apply_paths(neutral, create_dirs=False, selected=False)
    assert config.WORKSPACE_SELECTED is False
    return neutral


def test_scenario_placeholder_refusal_leads_to_a_working_project(fresh_dialog, tmp_path):
    """Scenario: an agent that selected the reported placeholder recovers.

    Given a fresh dialog in the empty state,
    when  the agent reads current_workspace and selects the path it reports
          (the placeholder), then follows the refusal to the project folder,
    then  the placeholder selection is refused with a usable next step, the
          project folder is created by that selection, and the file tools
          work on it in the same dialog.
    """
    agent = UniversalDevAgent()

    # given: the dialog is empty and its agent looks at the reported root
    current = agent.dispatch("current_workspace", {})
    assert current["workspace_selected"] is False
    reported_root = current["root"]
    assert Path(reported_root) == fresh_dialog
    assert current["neutral_root"] == str(fresh_dialog)

    # when: the agent selects exactly the path it was shown
    refused = agent.dispatch("set_workspace", {"path": reported_root})

    # then: the refusal is explicit and says what to do instead
    assert refused.get("ok") is False, refused
    assert refused.get("error_code") == "neutral_not_a_workspace"
    assert "set_workspace" in refused.get("suggestion", "")
    # ... and the dialog did not silently "select" the placeholder
    assert agent.dispatch("current_workspace", {})["workspace_selected"] is False

    # when: the agent selects the new project's folder (not created yet)
    project = tmp_path / "apps" / "chess"
    selected = agent.dispatch("set_workspace", {"path": str(project)})

    # then: the selection itself creates the folder and unblocks the tools
    assert selected.get("ok") is True, selected
    assert project.is_dir()
    assert agent.dispatch("current_workspace", {})["workspace_selected"] is True
    assert workspace_guard_error("assess_workspace", {}) is None

    written = agent.dispatch("propose_file", {
        "path": "index.html",
        "content": "<!doctype html><title>chess</title>",
    })
    assert written.get("ok") is True, written
    assert (project / "index.html").is_file()


def test_scenario_empty_state_cannot_be_retried_into_success(fresh_dialog):
    """Scenario: repeating the placeholder selection never turns into success.

    Given a fresh dialog whose agent repeats the selection of the reported
    placeholder (the exact behaviour that stalled a real dialog),
    when  the call is issued several times,
    then  every answer is a refusal and the dialog stays in the empty state,
          so a caller reading only ``ok`` cannot build a false loop.
    """
    agent = UniversalDevAgent()
    root = agent.dispatch("current_workspace", {})["root"]

    answers = [agent.dispatch("set_workspace", {"path": root}) for _ in range(3)]

    assert all(a.get("ok") is False for a in answers), answers
    assert {a.get("error_code") for a in answers} == {"neutral_not_a_workspace"}
    assert agent.dispatch("current_workspace", {})["workspace_selected"] is False


def test_scenario_new_project_folder_comes_from_the_selection(fresh_dialog, tmp_path):
    """Scenario: the project folder exists only after the selection.

    Given a fresh dialog that names the folder of a new project,
    when  the agent selects it,
    then  the folder is created by ``set_workspace`` (the step the prompt
          names) rather than by a child process, which the empty-state
          sandbox confines to the placeholder.
    """
    agent = UniversalDevAgent()
    project = tmp_path / "apps" / "chess"
    assert not project.exists()

    selected = agent.dispatch("set_workspace", {"path": str(project)})

    assert selected.get("ok") is True, selected
    assert project.is_dir()
    scan = agent.dispatch("scan_folder", {})
    assert scan.get("ok") is True, scan
