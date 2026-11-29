# -*- coding: utf-8 -*-
"""tests/scenarios/test_orchestrator_tool_gating.py - user-level scenario
for the orchestrator tool catalog and the disabled-tools blacklist.

Scenarios (given -> when -> then), walking the same public entry points
the platform and the UI use:

  Scenario 1 - every orchestrator prompt gets the English "## Available tools"
               catalog: a plain prompt keeps its text, gains the block, and
               the catalog lists only ENABLED tools (a disabled tool is
               absent while its neighbours remain).

  Scenario 2 - gating end-to-end through the agent dispatcher: an employee
               with read_file disabled cannot call it (structured error,
               nothing executed), other tools keep working, a custom function
               is listed in the prompt and gets blocked as well, and the
               model is never told it could call a disabled tool.

  Scenario 3 - the Functions tab renders the "System functions" section with
               one checkbox per system tool, and unchecking read_file + Save
               really persists it (new prompt without read_file, dispatcher
               blocks it).

  Scenario 4 - an employee realises the mistake, re-enables the tool via
               set_disabled_tools and reloads the page: the checkbox shows
               checked, the prompt lists the tool again and dispatch works.

  Scenario 5 - the canonical dev_agent and ya_agent prompts don't duplicate
               the tool catalog: they delegate the full list to the
               auto-added '## Available tools' block, keep their in-line
               usage rules, and contain no tool-catalog table.
"""
from __future__ import annotations

import importlib
import os
import shutil
import sys
import tempfile
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parent.parent.parent))

from tests._st_mock import StopRerun, install_streamlit_mock  # noqa: E402


@pytest.fixture
def isolated_data_dir():
    """Temporary DATA_DIR that isolates orchestrators from real data."""
    tmp = tempfile.mkdtemp(prefix="sagaai_scen_gating_")
    old_data_dir = os.environ.get("SAGAAI_DATA_DIR")
    os.environ["SAGAAI_DATA_DIR"] = tmp

    for m in list(sys.modules):
        if m == "ui" or m.startswith("ui."):
            sys.modules.pop(m, None)

    import core.paths
    old_values = {}
    for attr in ("DATA_DIR", "DB_PATH", "DEVAGENT_DB_PATH", "HISTORY_DIR", "SYSTEM_PROMPTS_DIR"):
        old_values[attr] = getattr(core.paths, attr, None)

    core.paths.DATA_DIR = tmp
    core.paths.DB_PATH = os.path.join(tmp, "sagaai.db")
    core.paths.DEVAGENT_DB_PATH = os.path.join(tmp, "devagent.db")
    core.paths.HISTORY_DIR = os.path.join(tmp, "history")
    core.paths.SYSTEM_PROMPTS_DIR = os.path.join(tmp, "system_prompts")

    from storage.db import reset_devagent_engine, reset_engine
    reset_engine()
    reset_devagent_engine()

    yield tmp

    reset_engine()
    reset_devagent_engine()

    if old_data_dir:
        os.environ["SAGAAI_DATA_DIR"] = old_data_dir
    else:
        os.environ.pop("SAGAAI_DATA_DIR", None)

    for attr in ("DATA_DIR", "DB_PATH", "DEVAGENT_DB_PATH", "HISTORY_DIR", "SYSTEM_PROMPTS_DIR"):
        if old_values.get(attr) is not None:
            setattr(core.paths, attr, old_values[attr])

    shutil.rmtree(tmp, ignore_errors=True)


@pytest.fixture
def orchid(isolated_data_dir):
    """A custom employee orchestrator with a known plain prompt."""
    from core.orchestrators import create_orchestrator
    slug = "gating_emp"
    assert create_orchestrator(slug, "GatingEmp", prompt_text="Be helpful.")
    return slug


# ─── Scenario 1: the prompt catalog lists only enabled tools ----------------

def test_prompt_gets_tool_catalog_excluding_disabled(isolated_data_dir, orchid):
    """Given an employee with a plain prompt and read_file disabled,
    when  the (strong assistant) prompt is built,
    then  the prompt keeps the base text, gains the '## Available tools'
          English block, read_file is absent from it while a neighbour tool
          is present, and the model is never told it could call read_file.
    """
    from core.orchestrators import (
        build_assistant_dicts,
        get_disabled_tools,
        set_disabled_tools,
    )

    assert set_disabled_tools(orchid, ["read_file"])
    assert get_disabled_tools(orchid) == ["read_file"]

    strong, _weak = build_assistant_dicts(orchid)
    prompt = strong["text"]

    assert prompt.startswith("Be helpful.")
    assert "## Available tools" in prompt
    assert "- `read_file`" not in prompt
    assert "- `scan_folder`" in prompt  # neighbour stays enabled


# ─── Scenario 2: dispatch blocks a disabled tool, not everything ------------

CUSTOM_FN_CODE = "def invoke(**kwargs):\n    return {'ok': True, 'source': 'sink_custom'}\n"


def test_gating_end_to_end_through_dispatcher(isolated_data_dir, orchid):
    """Given read_file and custom 'sink_probe' disabled on the employee,
    when  the agent (attached to that orchestrator) dispatches them and a
          still-enabled tool,
    then  the disabled calls return a structured disabled-error and execute
          nothing, the enabled tool works, and the prompt catalog hides both
          disabled names (the model cannot be misled).
    """
    from core.orchestrator_folders import save_orchestrator_function
    from core.orchestrators import build_assistant_dicts, set_disabled_tools
    from dev_agent.universal_agent import UniversalDevAgent

    assert save_orchestrator_function(orchid, "sink_probe", CUSTOM_FN_CODE)
    assert set_disabled_tools(orchid, ["read_file", "sink_probe"])

    agent = UniversalDevAgent()
    agent.attach_orchestrator(orchid)

    blocked = agent.dispatch("read_file", {"path": "missing.txt"})
    assert blocked["ok"] is False
    assert blocked.get("disabled") is True
    assert "disabled" in blocked.get("error", "").lower()

    # The custom function is loaded but must not execute while disabled.
    assert "sink_probe" in agent._extra
    blocked_custom = agent.dispatch("sink_probe", {})
    assert blocked_custom["ok"] is False
    assert blocked_custom.get("disabled") is True

    enabled = agent.dispatch("scan_folder", {})
    assert enabled["ok"] is True

    strong, _weak = build_assistant_dicts(orchid)
    prompt = strong["text"]
    assert "## Available tools" in prompt
    assert "- `read_file`" not in prompt
    assert "- `sink_probe`" not in prompt
    assert "- `scan_folder`" in prompt


# ─── Scenario 3: the Functions tab checkboxes persist the choice ------------

def test_functions_tab_uncheck_and_save_persists(isolated_data_dir, orchid):
    """Given the employee's Functions settings tab open with all system-tool
          checkboxes checked,
    when  the user unchecks read_file and clicks the save button,
    then  the real repository stores disabled_tools=['read_file'], the newly
          built prompt no longer lists read_file, and dispatch blocks it.
    """
    from core.orchestrators import build_assistant_dicts, get_disabled_tools
    from dev_agent.universal_agent import UniversalDevAgent

    with install_streamlit_mock() as st:
        settings_mod = importlib.import_module("ui.pages.orchestrator_settings")
        st.session_state.update({
            "_defaults_seeded": True,
            "ui_lang": "English",
            "current_page": f"orchestrator_settings:{orchid}",
        })

        def _render():
            try:
                settings_mod.page_orchestrator_settings(orchid)
            except StopRerun:
                pass

        _render()
        assert st.errors == [], "settings render emitted errors: %r" % st.errors

        checkbox_key = f"orch_sysfunc_{orchid}_read_file"
        rendered = {
            kwargs.get("key")
            for _name, _args, kwargs in st.calls
            if kwargs.get("key") == checkbox_key
        }
        assert checkbox_key in rendered, "read_file checkbox missing"

        # Real Streamlit updates the stateful slot before the user action.
        st.session_state[checkbox_key] = False
        st.click(f"orch_save_sysfunc_{orchid}")
        _render()

        assert st.errors == [], "save render emitted errors: %r" % st.errors

    assert get_disabled_tools(orchid) == ["read_file"]

    strong, _weak = build_assistant_dicts(orchid)
    assert "- `read_file`" not in strong["text"]

    agent = UniversalDevAgent()
    agent.attach_orchestrator(orchid)
    result = agent.dispatch("read_file", {"path": "whatever.txt"})
    assert result["ok"] is False
    assert result.get("disabled") is True


# ─── Scenario 4: re-enabling restores the checkbox, prompt and dispatch -----

def test_reenable_restores_checkbox_prompt_and_dispatch(isolated_data_dir, orchid):
    """Given read_file was disabled (previous session),
    when  the user re-enables it via set_disabled_tools and reloads the
          settings page,
    then  the checkbox renders checked, the prompt lists read_file again and
          the dispatcher executes it normally.
    """
    from core.orchestrators import (
        build_assistant_dicts,
        set_disabled_tools,
    )
    from dev_agent.universal_agent import UniversalDevAgent

    assert set_disabled_tools(orchid, ["read_file"])
    assert set_disabled_tools(orchid, [])  # re-enable everything

    with install_streamlit_mock() as st:
        settings_mod = importlib.import_module("ui.pages.orchestrator_settings")
        st.session_state.update({
            "_defaults_seeded": True,
            "ui_lang": "English",
            "current_page": f"orchestrator_settings:{orchid}",
        })
        try:
            settings_mod.page_orchestrator_settings(orchid)
        except StopRerun:
            pass
        assert st.errors == [], "settings render emitted errors: %r" % st.errors

        checkbox_calls = [
            kwargs
            for _name, _args, kwargs in st.calls
            if kwargs.get("key") == f"orch_sysfunc_{orchid}_read_file"
        ]
        assert checkbox_calls, "read_file checkbox missing"
        assert checkbox_calls[-1]["value"] is True, "checkbox not re-checked"

    strong, _weak = build_assistant_dicts(orchid)
    assert "- `read_file`" in strong["text"]

    agent = UniversalDevAgent()
    agent.attach_orchestrator(orchid)
    result = agent.dispatch("read_file", {"path": "tests/scenarios/test_orchestrator_tool_gating.py"})
    assert result["ok"] is True, result

# ─── Scenario 5: canonical prompts delegate the catalog -----------------------

CANONICAL_PROMPT_FILES = {
    "dev_agent": (
        Path(__file__).resolve().parent.parent.parent
        / "dev_agent" / "system_prompt.md"
    ),
    "ya_agent": (
        Path(__file__).resolve().parent.parent.parent
        / "defaults" / "orchestrators" / "ya_agent" / "system_prompt.md"
    ),
}


def test_canonical_prompts_do_not_duplicate_the_tool_catalog():
    """Given the canonical prompt files shipped with the repository,
    when  they are inspected,
    then  each prompt delegates the full tool list to the auto-added
          '## Available tools' block, keeps its tool-usage rules in-line
          and contains no duplicated tool-catalog table; dev_agent is v3.37
          and ya_agent is v2.13. The batch-calls rule, the verbatim
          user-supplied-plan branch, the generated-PROJECT_MAP rule, the
          Stage 0 recent-workspaces menu (v3.21), the fenced-JSON-only
          contract (v3.22, revised in v3.35), the subagent stop/transcript
          rules (v3.26),
          the result-collection rule (v3.27), the working-memory rules
          (v3.28), the workflow-cycle rules (v3.29) and the command
          policy that follows the scanner (v3.31) and the memory / journal
          applicability rule (v3.32) and the journal-location / archiving
          rules (v3.33) and the empty-state folder rule (v3.34) and the
          prefix-stability rule with the fenced-JSON-only contract (v3.35)
          are pinned here as invariants.
    """
    dev = CANONICAL_PROMPT_FILES["dev_agent"].read_text(encoding="utf-8")
    ya = CANONICAL_PROMPT_FILES["ya_agent"].read_text(encoding="utf-8")

    # Version headers carry the bumped versions.
    assert dev.splitlines()[0].endswith("(v3.37)"), dev.splitlines()[0]
    assert ya.splitlines()[0].endswith("(v2.13)"), ya.splitlines()[0]

    # Memory-mechanism invariant (v3.32): the applicability rule of the task
    # journal lives in the platform block, so the role prompt never demands a
    # journal for every task and points at long-term memory for the rest.
    assert "## Task journal (task_state)" in dev
    assert "needs no journal" in dev
    assert "long-term memory" in dev

    # RAG context-restore invariant (v3.14): hits carry ids and the
    # follow-up tool is described inline.
    assert "RAG context restore" in dev
    assert "rag_get_chunks" in dev

    # Thread-search invariant (v3.15): the three dialog tools are described
    # inline in the prompt's tool-usage rules.
    assert "search_in_threads" in dev
    assert "list_threads" in dev
    assert "read_thread" in dev

    # Batch-calls rule invariants (v3.13 / v2.9).
    assert "Several calls per message (batch)" in dev
    assert "No shared target." in dev
    assert "No dependency on results." in dev
    assert "No confirmation stops." in dev
    assert "Tests: independent only." in dev
    assert "Несколько вызовов за сообщение (батч)" in ya

    # Empty-state isolation invariants (v3.16 / v2.10): both prompts describe
    # the workspace guard, the neutral code-mode escape hatch and the
    # dialog-scoped journal; DevAgent additionally pins the upload rule.
    for text in (dev, ya):
        assert "workspace_not_selected" in text
        assert "workspace_selected: false" in text
        assert "<history>/<thread_id>/task_states/" in text
    assert "ONLY storage location" in dev
    assert "Вложения диалога хранятся только в history/<tid>/files" in ya

    # Compact task-state restore invariant (v3.17): the digest mode and the
    # budgeted injection are described inline.
    assert "task_state_read(compact=True)" in dev

    # Generated-PROJECT_MAP invariant (v3.18): hand edits are forbidden and
    # the map is updated through the project's generator (or write_project_map
    # with the complete descriptions dict); staleness = fingerprint mismatch.
    assert "`PROJECT_MAP.md` is a generated file - never edit it by hand" in dev
    assert "write_project_map(responsibilities=...)" in dev
    assert "build_project_map()['fingerprint']" in dev

    # Verbatim user-supplied-plan branch invariants.
    assert "User-supplied plan (verbatim acceptance)" in dev
    assert "Готовый план пользователя (принятие дословно)" in ya

    # Stage 0 recent-workspaces menu invariant (v3.21): a request implying a
    # concrete existing project gets the numbered recent-folders menu instead
    # of a plain-prose request for a typed path.
    assert "A concrete existing project is implied" in dev
    assert "IMMEDIATELY offer the numbered list of recent workspaces" in dev

    # Fenced-JSON-only contract invariant (v3.35): a tool call is a fenced
    # JSON block and nothing else; no provider markup is taught as a style.
    assert "One format: a fenced JSON block." in dev
    assert "Tool calls MUST be emitted as fenced JSON blocks" in dev
    assert "DSML/XML/HTML tags are never parsed" not in dev
    assert "Don't use DSML anymore" not in dev
    assert "JSON-first, DSML fallback" not in dev

    # Origin-attribution rule invariant (v3.23): code, docs and tests must
    # stay technically self-sufficient and never name the source of an idea.
    assert "Never cite the origin of a requirement or a design idea" in dev
    assert "must not name the source of the idea" in dev

    # Result-collection rule invariant (v3.27): a status is not a result -
    # an unfinished run must not hand anything over as one.
    assert "subagent_result" in dev
    assert "ready: false" in dev

    # Working-memory invariant (v3.28): the prompt names the two stores, the
    # `memory:` prefix, the second allowed root and the empty-state rule.
    assert "## 18. WORKING MEMORY" in dev
    assert "memory:registry.md" in dev
    assert "even when\nno project folder is selected" in dev
    assert "previous layout" in dev
    assert "Path escapes project root" in dev

    # Workflow-cycle invariant (v3.29): a non-trivial change on an existing
    # project starts with a read-only swarm survey, architecture and a spec,
    # and the spec is re-checked before the final report. The spec (v3.30)
    # covers THIS change only and lives in scratch.
    assert "Analysis before the plan (existing project)" in dev
    assert "Swarm survey" in dev
    assert ".dev_agent/scratch/task_spec.md" in dev
    assert "never of the project" in dev
    assert "<task_dir>/spec.md" not in dev
    assert "Spec check" in dev

    # Linters invariant (v3.29): the project's own linters run before the
    # test tiers, with the project config as the only authority.
    assert "Tier 0 - Linters on touched files" in dev
    assert "the project's config is the only authority" in dev

    # Approved-series invariant (v3.29): an approved series keeps running
    # across items and its map lives in a file of its own.
    assert "**Approved series.**" in dev
    assert "<task_dir>/series.md" in dev

    # Stale single-call wording is gone from both prompts.
    assert "One tool call per message" not in dev
    assert "Один вызов инструмента на сообщение" not in ya

    # Both prompts delegate the catalog to the auto-added block.
    assert "## Available tools" in dev
    assert "## Available tools" in ya

    # The in-line usage rules survived the table removal.
    assert "Call only the tools listed in that block" in dev
    assert "Вызывайте только перечисленные в нём инструменты" in ya

    # No duplicated tool-catalog table remains in either prompt.
    assert "| Tool | Purpose |" not in dev
    assert "| Инструмент | Назначение |" not in ya
