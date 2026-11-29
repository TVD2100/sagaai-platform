# -*- coding: utf-8 -*-
"""tests/test_workspace_neutral_rejection.py - the empty state cannot be "selected".

A fresh dialog starts on the neutral root: a technical placeholder, not a
chosen project. ``set_workspace`` used to accept that very path and answer
``ok: true``, while the workspace guard kept every file tool blocked - so the
caller saw success and a refusal for the same folder, with no signal saying
which of the two was true, and repeated the pair indefinitely.

Covers:
  * ``set_workspace`` rejects the neutral root and anything inside it;
  * ``set_target_file`` rejects a file that lives in the neutral tree;
  * no call reports success while the file tools stay blocked;
  * the rejection names a usable destination instead of only refusing;
  * a real folder still selects and unblocks the file tools.
"""
import importlib
import os
import sys
from pathlib import Path

import pytest

sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))

from dev_agent import config  # noqa: E402
from dev_agent import workspace_binding as wb  # noqa: E402
from dev_agent import workspace_tools as wt  # noqa: E402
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
def neutral(tmp_path, monkeypatch):
    """Point the empty state at a temp neutral root and enter it.

    The real neutral root is a runtime folder of the installation; a test
    that writes into it would leave the installation dirty, so the constant
    is replaced with a temporary one for the duration of a test.
    """
    root = (tmp_path / "neutral").resolve()
    root.mkdir(parents=True, exist_ok=True)
    monkeypatch.setattr(config, "NEUTRAL_ROOT", root)
    config.apply_paths(root, create_dirs=False, selected=False)
    assert config.WORKSPACE_SELECTED is False
    assert config.PROJECT_ROOT == root
    return root


# -- set_workspace: the placeholder is not a project ---------------------------

def test_set_workspace_rejects_the_neutral_root(neutral):
    res = wt.set_workspace(str(neutral))

    assert res["ok"] is False, res
    assert res.get("error_code") == "neutral_not_a_workspace"
    assert res.get("error")
    # The refusal must not move the state anywhere: still the empty state.
    assert config.WORKSPACE_SELECTED is False
    assert config.PROJECT_ROOT == neutral


def test_set_workspace_rejects_a_path_inside_the_neutral_tree(neutral):
    target = neutral / "apps" / "chess"

    res = wt.set_workspace(str(target))

    assert res["ok"] is False, res
    assert res.get("error_code") == "neutral_not_a_workspace"
    # Rejected before any folder is created on the caller's behalf.
    assert not target.exists()
    assert config.WORKSPACE_SELECTED is False


def test_set_workspace_error_names_a_usable_destination(neutral):
    res = wt.set_workspace(str(neutral))
    text = " ".join(str(res.get(key, "")) for key in ("error", "suggestion"))

    assert "set_workspace" in text
    assert "apps" in text


# -- set_target_file: single-file mode cannot live in the placeholder ----------

def test_set_target_file_rejects_a_file_in_the_neutral_tree(neutral):
    script = neutral / "probe.py"
    script.write_text("x = 1\n", encoding="utf-8")

    res = wt.set_target_file(str(script))

    assert res["ok"] is False, res
    assert res.get("error_code") == "neutral_not_a_workspace"
    assert config.TARGET_FILE in (None, "")


# -- the invariant that broke: success and a refusal for the same folder ------

def test_neutral_choice_never_reports_success_while_tools_stay_blocked(neutral):
    agent = UniversalDevAgent()

    switch = agent.dispatch("set_workspace", {"path": str(neutral)})
    blocked = workspace_guard_error("assess_workspace", {}) is not None

    assert not (switch.get("ok") is True and blocked), (
        "set_workspace answered ok while the file tools stay blocked - "
        "the caller has no way to tell a real selection from the placeholder"
    )
    assert switch.get("ok") is False
    assert blocked is True


# -- current_workspace: the placeholder is labelled, not suggested ------------

def test_current_workspace_marks_the_placeholder_in_the_empty_state(neutral):
    res = wt.current_workspace()

    assert res["workspace_selected"] is False
    # ``root`` keeps its meaning for the UI; the placeholder is named
    # separately so a caller can tell it from a folder that may be selected.
    assert Path(res["neutral_root"]) == neutral
    assert "apps" in res["apps_dir"]
    assert "set_workspace" in res["hint"]


def test_current_workspace_has_no_placeholder_for_a_selected_folder(neutral, tmp_path):
    folder = tmp_path / "project"
    folder.mkdir()
    switch = wt.set_workspace(str(folder))
    assert switch.get("ok") is True, switch

    res = wt.current_workspace()

    assert res["workspace_selected"] is True
    assert "neutral_root" not in res
    assert "apps_dir" not in res


def test_set_workspace_description_warns_about_the_placeholder():
    from dev_agent.tool_catalog_data import WORKSPACE_TOOL_CATALOG

    entry = next(t for t in WORKSPACE_TOOL_CATALOG if t["name"] == "set_workspace")
    desc = entry["desc"]

    assert "placeholder" in desc or "empty state" in desc
    assert "creates" in desc


# -- guard: a real folder still works -----------------------------------------

def test_a_real_folder_still_selects_and_unblocks_the_file_tools(neutral, tmp_path):
    agent = UniversalDevAgent()
    assert agent.dispatch("read_file", {"path": "a.txt"}).get("workspace_not_selected") is True

    folder = tmp_path / "project"
    folder.mkdir()
    (folder / "a.txt").write_text("hello", encoding="utf-8")

    switch = agent.dispatch("set_workspace", {"path": str(folder)})
    assert switch.get("ok") is True, switch
    assert config.WORKSPACE_SELECTED is True
    assert workspace_guard_error("assess_workspace", {}) is None

    read = agent.dispatch("read_file", {"path": "a.txt"})
    assert read.get("ok") is True, read
    assert "hello" in read["content"]
