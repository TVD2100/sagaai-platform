# -*- coding: utf-8 -*-
"""tests/test_task_state.py - unit tests for the per-thread task-state journal.

Covers the dev_agent.task_state module (journal rendering/parsing, section
updates, step marking with Progress regeneration, archiving, legacy
migration, and the context-injection helper) plus the ToolExecutor
task_state_* tool methods.

Uses an isolated temporary workspace via set_target_root so the tests never
write into the real project root, and an isolated thread id so journal files
are written into TASK_STATE__<thread_id>.md under the temp root.
"""
from pathlib import Path

import pytest

from dev_agent import config
from dev_agent import task_state as ts


@pytest.fixture
def sandbox(tmp_path):
    """Repoint DevAgent at a temp workspace and isolate the thread id."""
    old_root = config.PROJECT_ROOT
    old_thread = config.ACTIVE_THREAD_ID
    try:
        config.set_target_root(tmp_path)
        config.ACTIVE_THREAD_ID = "test_thread_123"
        yield tmp_path
    finally:
        config.set_target_root(old_root)
        config.ACTIVE_THREAD_ID = old_thread


PLAN_TEXT = (
    "### Step 1 - Data layer\n"
    "- verification: run tests/test_step1.py\n"
    "### Step 2 - API layer\n"
    "- verification: run tests/test_step2.py\n"
)


# --- Journal structure & parsing ----------------------------------------

def test_journal_file_name_embeds_thread_id(sandbox):
    ts.ensure_task_state_file()
    path = ts.task_state_path()
    assert path.name == "TASK_STATE__test_thread_123.md"
    # The journal belongs to the dialog: it lives in the dialog's own folder
    # in the data dir, so switching the workspace cannot lose it.
    assert path.parent.name == "task_states"
    assert path.parent.parent.name == "test_thread_123"
    assert path.parent.parent.parent == Path(
        __import__("core.paths", fromlist=["HISTORY_DIR"]).HISTORY_DIR)


def test_build_contains_all_sections():
    text = ts.build_task_state(
        task="Build X", architecture="modular", plan=PLAN_TEXT,
        progress="none", handoff="handoff facts",
    )
    assert "## Active Task" in text
    assert "## Task History" in text
    for title in ("Task", "Architecture", "Plan", "Progress", "Handoff"):
        assert ("### " + title) in text
    assert "Build X" in text
    assert "### Step 1 - Data layer" in text


def test_split_active_sections_roundtrip():
    text = ts.build_task_state(
        task="Build X", architecture="modular", plan=PLAN_TEXT, handoff="facts",
    )
    top = ts._split_top_sections(text)
    active = ts._split_active_sections(top["active_task"])
    assert active["task"] == "Build X"
    assert active["architecture"] == "modular"
    assert "Step 1" in active["plan"]
    assert active["handoff"] == "facts"


def test_extract_step_ids():
    text = ts.build_task_state(task="t", plan=PLAN_TEXT)
    assert ts.extract_step_ids(text) == ["step_1", "step_2"]


def test_parse_step_handles_variants():
    assert ts._parse_step("### Step 1 - Title")["id"] == "step_1"
    assert ts._parse_step("### Step 2 -- Title")["id"] == "step_2"
    assert ts._parse_step("### Step 3 : Title")["id"] == "step_3"
    assert ts._parse_step("### Step 10\u2014Title")["id"] == "step_10"


# --- File operations ----------------------------------------------------

def test_ensure_and_read_roundtrip(sandbox):
    res = ts.ensure_task_state_file()
    assert res.get("ok") and res.get("wrote")
    assert res.get("thread_id") == "test_thread_123"
    r = ts.read_task_state()
    assert r["ok"] and r["exists"]
    assert r["path"].endswith("TASK_STATE__test_thread_123.md")
    assert r["thread_id"] == "test_thread_123"
    assert set(r["sections"]) == {"task", "architecture", "plan", "progress",
                                "handoff", "analysis", "requests"}
    assert r["history"] == []


def test_ensure_existing_not_overwritten(sandbox):
    ts.ensure_task_state_file()
    path = ts.task_state_path()
    path.write_text("custom\n", encoding="utf-8")
    res = ts.ensure_task_state_file()
    assert res.get("ok") and not res.get("wrote")
    assert path.read_text(encoding="utf-8") == "custom\n"
    res2 = ts.ensure_task_state_file(force=True)
    assert res2.get("ok") and res2.get("wrote")
    assert path.read_text(encoding="utf-8") != "custom\n"


def test_update_section_preserves_others(sandbox):
    ts.ensure_task_state_file()
    ts.update_task_state_section("task", "Goal A")
    ts.update_task_state_section("plan", PLAN_TEXT)
    ts.update_task_state_section("handoff", "fact-1")
    r = ts.read_task_state()
    assert r["sections"]["task"] == "Goal A"
    assert r["sections"]["handoff"] == "fact-1"
    assert r["sections"]["architecture"] == "_(not set)_"
    assert r["step_ids"] == ["step_1", "step_2"]


def test_update_section_unknown_rejected(sandbox):
    ts.ensure_task_state_file()
    res = ts.update_task_state_section("bogus", "x")
    assert not res.get("ok")
    assert "Unknown section" in res.get("error", "")


def test_mark_step_updates_status_and_progress(sandbox):
    ts.ensure_task_state_file()
    ts.update_task_state_section("plan", PLAN_TEXT)
    res = ts.update_plan_step_status(
        "step_1", status="done", verification="12 passed", result="module created",
    )
    assert res.get("ok") and res.get("status") == "done"
    r = ts.read_task_state()
    assert "(status: done)" in r["sections"]["plan"]
    assert "- verification: 12 passed" in r["sections"]["plan"]
    assert "- result: module created" in r["sections"]["plan"]
    assert "- [x] Step 1 - Data layer" in r["sections"]["progress"]
    assert "- [ ] Step 2 - API layer" in r["sections"]["progress"]
    assert "Progress: 1/2 steps done." in r["sections"]["progress"]


def test_mark_step_records_context_for_next_step(sandbox):
    ts.ensure_task_state_file()
    ts.update_task_state_section("plan", PLAN_TEXT)
    res = ts.update_plan_step_status(
        "step_1", status="done", context="storage API chosen: SQLite",
    )
    assert res.get("ok")
    r = ts.read_task_state()
    assert "- context: storage API chosen: SQLite" in r["sections"]["plan"]


def test_mark_step_replaces_existing_meta(sandbox):
    ts.ensure_task_state_file()
    ts.update_task_state_section("plan", PLAN_TEXT)
    ts.update_plan_step_status("step_1", status="done", verification="a", result="b")
    ts.update_plan_step_status("step_1", status="done", verification="c", result="d")
    r = ts.read_task_state()
    plan = r["sections"]["plan"]
    assert "- verification: c" in plan
    assert "- result: d" in plan
    assert "- verification: a" not in plan
    assert "- result: b" not in plan


def test_mark_step_unknown_fails(sandbox):
    ts.ensure_task_state_file()
    ts.update_task_state_section("plan", PLAN_TEXT)
    res = ts.update_plan_step_status("step_9")
    assert not res.get("ok")
    assert "Step not found" in res.get("error", "")


def test_mark_step_invalid_status_fails(sandbox):
    ts.ensure_task_state_file()
    ts.update_task_state_section("plan", PLAN_TEXT)
    res = ts.update_plan_step_status("step_1", status="bogus")
    assert not res.get("ok")
    assert "Invalid status" in res.get("error", "")


# --- Lifecycle: archive and never delete ---------------------------------

def test_clear_archives_active_task_and_keeps_file(sandbox):
    ts.ensure_task_state_file()
    ts.update_task_state_section("task", "Task One")
    ts.update_task_state_section("plan", PLAN_TEXT)
    ts.update_plan_step_status("step_1", status="done", result="layer done")
    path = ts.task_state_path()
    res = ts.clear_task_state()
    assert res.get("ok") and res.get("archived")
    assert path.exists(), "journal file must never be deleted"
    r = ts.read_task_state()
    assert len(r["history"]) == 1
    entry = r["history"][0]
    assert entry["task"] == "Task One"
    assert entry["completed_steps"] == "1/2"
    assert "layer done" in entry["summary"]
    res2 = ts.clear_task_state()
    assert res2.get("ok") and not res2.get("archived")


def test_archive_and_start_task_appends_to_same_journal(sandbox):
    first = ts.archive_and_start_task(task="Task One", plan=PLAN_TEXT)
    assert first.get("ok") and not first.get("archived_previous")
    ts.update_plan_step_status("step_1", status="done", context="fact-A")
    second = ts.archive_and_start_task(
        task="Task Two", plan="### Step 1 - New data\n"
    )
    assert second.get("ok") and second.get("archived_previous")
    assert second["path"] == first["path"], "same thread must reuse the SAME journal"
    r = ts.read_task_state()
    assert r["sections"]["task"] == "Task Two"
    assert len(r["history"]) == 1
    assert r["history"][0]["task"] == "Task One"
    assert "fact-A" in r["history"][0]["summary"]


def test_history_survives_multiple_tasks(sandbox):
    for name in ("T1", "T2", "T3"):
        ts.archive_and_start_task(task=name)
        assert ts.read_task_state()["sections"]["task"] == name
    r = ts.read_task_state()
    assert len(r["history"]) == 2
    assert [e["task"] for e in r["history"]] == ["T1", "T2"]


# --- Legacy migration ----------------------------------------------------

def test_legacy_root_file_migrated_once(sandbox):
    legacy = config.PROJECT_ROOT / ts.TASK_STATE_FILENAME
    legacy.write_text(
        "# Task State\n\n"
        "## Task\n\nLegacy Goal\n\n"
        "## Plan\n\n### Step 1 - Old work\n- result: old-result\n",
        encoding="utf-8",
    )
    ts.ensure_task_state_file()
    journal = ts.task_state_path()
    assert journal.exists()
    assert not legacy.exists(), "legacy file must be renamed after migration"
    assert legacy.with_suffix(".md.legacy").exists()
    r = ts.read_task_state()
    assert len(r["history"]) == 1
    assert r["history"][0]["task"] == "Legacy Goal"
    assert "old-result" in r["history"][0]["summary"]


# --- Context injection helper -------------------------------------------

def test_context_helper_missing_returns_none(sandbox):
    assert ts.task_state_for_context() is None


def test_context_helper_returns_block_with_meta(sandbox):
    ts.archive_and_start_task(task="Goal A")
    block = ts.task_state_for_context()
    assert block is not None
    assert block.startswith("CURRENT TASK STATE:")
    assert "thread_id: test_thread_123" in block
    assert "task_state_file:" in block
    assert "Goal A" in block


def test_context_includes_recent_history(sandbox):
    ts.archive_and_start_task(
        task="Finished job", plan="### Step 1 - X\n- verification: t\n"
    )
    ts.update_plan_step_status("step_1", status="done", context="kept-fact")
    ts.archive_and_start_task(task="Current job")
    block = ts.task_state_for_context()
    assert block is not None
    assert "## Recent Task History" in block
    assert "Finished job" in block
    assert "kept-fact" in block
    assert "Current job" in block


def test_context_helper_truncates(sandbox, monkeypatch):
    ts.ensure_task_state_file()
    ts.update_task_state_section("task", "x" * 200)
    monkeypatch.setattr(ts, "MAX_STATE_CHARS", 100)
    block = ts.task_state_for_context()
    assert block is not None
    assert "[truncated]" in block


# --- ToolExecutor integration --------------------------------------------

def test_tool_methods_roundtrip(sandbox):
    from dev_agent.tool_executor import ToolExecutor
    ex = ToolExecutor()
    init = ex.task_state_init(
        task="Build X", architecture="modular", plan=PLAN_TEXT,
    )
    assert init.get("ok")
    assert init.get("step_ids") == ["step_1", "step_2"]
    assert init.get("thread_id") == "test_thread_123"
    read = ex.task_state_read()
    assert read.get("ok") and read.get("exists")
    assert read["sections"]["task"] == "Build X"
    compact = ex.task_state_read(compact=True)
    assert compact.get("ok") and compact.get("compact") is True
    assert compact["sections"] == {}
    assert "Build X" in compact["digest"]
    mark = ex.task_state_mark_step(
        "step_1", status="done", verification="ok", context="ctx"
    )
    assert mark.get("ok")
    upd = ex.task_state_update("handoff", "fact-1")
    assert upd.get("ok") and upd.get("section") == "handoff"
    archived = ex.task_state_clear()
    assert archived.get("ok") and archived.get("archived")


def test_tool_init_archives_previous_task(sandbox):
    from dev_agent.tool_executor import ToolExecutor
    ex = ToolExecutor()
    ex.task_state_init(task="First", plan=PLAN_TEXT)
    ex.task_state_update("handoff", "first-fact")
    res = ex.task_state_init(task="Second", plan="### Step 1 - S\n")
    assert res.get("ok") and res.get("archived_previous")
    read = ex.task_state_read()
    assert read["sections"]["task"] == "Second"
    assert read["history"][0]["task"] == "First"
    assert "first-fact" in read["history"][0]["summary"]


def test_tool_catalog_lists_task_state_tools():
    from dev_agent.tool_executor import TOOL_CATALOG
    names = {e["name"] for e in TOOL_CATALOG}
    for expected in ("task_state_init", "task_state_read", "task_state_update",
                     "task_state_mark_step", "task_state_clear"):
        assert expected in names


# --- agent_loop wiring ----------------------------------------------------

def test_agent_loop_helpers_present():
    from dev_agent import agent_loop
    assert callable(agent_loop._maybe_task_state_context)
    assert callable(agent_loop.refresh_context_snapshots)
    assert callable(agent_loop._snapshot_kind_of)
    # The task-state block is appended to the history chain as an append-only
    # snapshot (once, and only when its content changed) instead of being
    # re-injected on every request.
    state = agent_loop.AgentLoopState()
    state.history = [{"role": "user", "content": "hi"}]
    original = agent_loop._maybe_task_state_context
    try:
        agent_loop._maybe_task_state_context = lambda: "CURRENT TASK STATE:\nT"
        assert agent_loop.refresh_context_snapshots(state) == 1
        assert state.history[-1]["role"] == "system"
        assert state.history[-1]["hidden"] is True
        assert agent_loop._snapshot_kind_of(state.history[-1]) == "task_state"
        assert agent_loop.refresh_context_snapshots(state) == 0
    finally:
        agent_loop._maybe_task_state_context = original


# --- New v3.1 capabilities: analysis/requests, task_dir, progress markers,
# --- and canonical context-section order ---------------------------------

def test_analysis_and_requests_sections_roundtrip(sandbox):
    ts.ensure_task_state_file()
    ts.update_task_state_section("analysis", "tried X, failed with Y")
    ts.update_task_state_section("requests", "- confirm the API choice\n- resolved: kept SQLite")
    r = ts.read_task_state()
    assert r["sections"]["analysis"] == "tried X, failed with Y"
    assert "confirm the API choice" in r["sections"]["requests"]
    assert "kept SQLite" in r["sections"]["requests"]


def test_build_scaffolds_all_seven_sections():
    text = ts.build_task_state(task="T", plan=PLAN_TEXT)
    for title in ("Task", "Architecture", "Plan", "Progress", "Handoff",
                  "Analysis", "Requests"):
        assert ("### " + title) in text


def test_start_task_allocates_numbered_task_dir(sandbox):
    res = ts.archive_and_start_task(task="Task One", plan=PLAN_TEXT)
    assert res.get("ok")
    task_dir = res["task_dir"]
    assert task_dir.endswith("task_1")
    assert task_dir.startswith(str(sandbox))
    # On disk the folder carries the `(current)` marker; the journal stores
    # the PLAIN path. current_task_dir() resolves the marked form.
    resolved = ts.current_task_dir()
    assert resolved is not None and resolved.exists()
    assert resolved.name in ("task_1", "task_1 (current)")
    text = ts.task_state_path().read_text(encoding="utf-8")
    assert f"- task_dir: {task_dir}" in text
    r = ts.read_task_state()
    assert r["task_dir"] == task_dir


def test_next_task_gets_next_number_and_moves_current_marker(sandbox):
    first = ts.archive_and_start_task(task="T1")
    second = ts.archive_and_start_task(task="T2")
    assert Path(first["task_dir"]).name == "task_1"
    assert Path(second["task_dir"]).name == "task_2"
    base = first["task_dir"].rsplit("/", 1)[0]
    assert Path(base, "task_1").exists()
    assert Path(base, "task_2 (current)").exists()


def test_mark_in_progress_shows_tilde_marker(sandbox):
    ts.archive_and_start_task(task="T", plan=PLAN_TEXT)
    res = ts.update_plan_step_status("step_1", status="in_progress")
    assert res.get("ok") and res.get("status") == "in_progress"
    r = ts.read_task_state()
    assert "- [~] Step 1 - Data layer" in r["sections"]["progress"]
    assert "(status: in_progress)" in r["sections"]["plan"]


def test_mark_done_then_pending_toggles_markers(sandbox):
    ts.archive_and_start_task(task="T", plan=PLAN_TEXT)
    ts.update_plan_step_status("step_1", status="done")
    ts.update_plan_step_status("step_1", status="pending")
    r = ts.read_task_state()
    progress = r["sections"]["progress"]
    assert "- [ ] Step 1 - Data layer" in progress
    assert "- [ ] Step 2 - API layer" in progress
    assert "Progress: 0/2 steps done." in progress


def test_context_section_order_matches_canon(sandbox):
    ts.archive_and_start_task(task="Order check", architecture="modular",
                              plan=PLAN_TEXT)
    ts.update_task_state_section("analysis", "- thought A")
    ts.update_task_state_section("requests", "- question B")
    ts.update_task_state_section("handoff", "fact-H")
    block = ts.task_state_for_context()
    assert block is not None
    # The exact canonical order required by the prompts.
    positions = [
        block.index("### Task"),
        block.index("### Progress"),
        block.index("### Handoff"),
        block.index("### Plan"),
        block.index("### Analysis"),
        block.index("### Requests"),
        block.index("### Architecture"),
    ]
    assert positions == sorted(positions)
    assert "- task_dir:" in block


# --- Empty workspace state (workspace isolation v2) ----------------------

@pytest.fixture
def empty_state_sandbox(tmp_path):
    """Empty workspace state with the journal expected in the dialog folder."""
    import core.paths as paths_mod
    old_state = config.snapshot_state()
    old_history = paths_mod.HISTORY_DIR
    try:
        config.apply_paths(config.NEUTRAL_ROOT, create_dirs=False, selected=False)
        config.ACTIVE_THREAD_ID = "test_thread_empty"
        paths_mod.HISTORY_DIR = str(tmp_path / "history")
        yield tmp_path
    finally:
        config.restore_state(old_state)
        paths_mod.HISTORY_DIR = old_history


def test_empty_state_journal_lives_in_thread_dir(empty_state_sandbox):
    """With no workspace selected the journal is stored in the dialog folder."""
    res = ts.ensure_task_state_file()
    assert res.get("ok") and res.get("wrote")
    expected_dir = empty_state_sandbox / "history" / "test_thread_empty" / "task_states"
    path = Path(res["path"])
    assert path.parent == expected_dir
    assert path.name == "TASK_STATE__test_thread_empty.md"
    assert path.exists()

    ts.update_task_state_section("task", "Goal E")
    r = ts.read_task_state()
    assert r["exists"] and Path(r["path"]) == path
    assert r["sections"]["task"] == "Goal E"


def test_empty_state_task_folders_live_in_thread_dir(empty_state_sandbox):
    """Per-task working folders follow the journal into the dialog folder."""
    ts.archive_and_start_task("Empty-state task", plan=PLAN_TEXT)
    r = ts.read_task_state()
    base = empty_state_sandbox / "history" / "test_thread_empty" / "task_states"
    assert Path(r["task_dir"]).parent == base
    resolved = ts.current_task_dir()
    assert resolved is not None and resolved.parent == base
    assert r["step_ids"] == ["step_1", "step_2"]


def test_empty_state_context_injection_keeps_thread_path(empty_state_sandbox):
    """The injected context block still points the model at the journal."""
    ts.archive_and_start_task("Ctx task", plan=PLAN_TEXT)
    text = ts.task_state_for_context()
    assert text is not None
    assert "thread_id: test_thread_empty" in text
    assert str(empty_state_sandbox / "history" / "test_thread_empty" / "task_states") in text



# --- Compact digest & budgeted injection (self-reflection item 2) ---------


def test_compact_read_returns_digest_without_full_content(sandbox):
    ts.archive_and_start_task(task='Goal C', plan=PLAN_TEXT)
    ts.update_task_state_section('handoff', 'handoff-fact-C')
    ts.update_plan_step_status('step_1', status='done', context='kept-ctx-C')
    r = ts.read_task_state(compact=True)
    assert r['ok'] and r['exists'] and r['compact'] is True
    assert r['content'] == ''
    assert r['sections'] == {}
    digest = r['digest']
    assert digest.startswith('COMPACT TASK STATE:')
    assert 'Goal C' in digest
    assert '1/2 done' in digest
    assert 'handoff-fact-C' in digest
    assert 'kept-ctx-C' in digest
    assert 'task_state_read() for the full journal' in digest
    assert r['task_dir'] and r['task_dir'] in digest
    assert r['step_ids'] == ['step_1', 'step_2']
    full = ts.read_task_state()
    assert full['compact'] is False
    assert full['sections']['task'] == 'Goal C'
    assert full['digest'] == ''


def test_compact_read_missing_journal_is_not_an_error(sandbox):
    r = ts.read_task_state(compact=True)
    assert r['ok'] and r['exists'] is False and r['compact'] is True
    assert r['digest'] == ''


def _big_plan_lines():
    lines = []
    for i in range(1, 9):
        lines.append(f'### Step {i} - Step number {i}')
        lines.append(f'- verification: t{i}')
        lines.append('- result: filler ' + ('z' * 300))
    return '\n'.join(lines)


def test_compact_digest_keeps_newest_plan_facts(sandbox):
    ts.archive_and_start_task(task='Big plan', plan=_big_plan_lines())
    ts.update_plan_step_status('step_8', status='in_progress',
                               context='LATEST-FACT-MARKER')
    digest = ts.read_task_state(compact=True)['digest']
    assert 'LATEST-FACT-MARKER' in digest
    assert '### Plan (condensed, freshest facts kept)' in digest


def test_context_injection_keeps_newest_plan_facts(sandbox):
    ts.archive_and_start_task(task='Big plan', plan=_big_plan_lines())
    ts.update_plan_step_status('step_8', status='in_progress',
                               context='LATEST-INJECT-MARKER')
    block = ts.task_state_for_context()
    assert block is not None
    assert 'LATEST-INJECT-MARKER' in block
    assert '### Step 1 - Step number 1' in block
    assert '[omitted' in block


def test_context_injection_stays_within_hard_cap(sandbox, monkeypatch):
    monkeypatch.setattr(ts, 'MAX_STATE_CHARS', 4000)
    ts.archive_and_start_task(task='Budget check', plan=PLAN_TEXT)
    ts.update_task_state_section('handoff', 'h' * 5000)
    block = ts.task_state_for_context()
    assert block is not None
    assert len(block) <= 4000 + 25
    assert 'h' * 100 in block


# --- Duplicate task_NN folder resilience ----------------------------------


def test_clear_current_marker_merges_duplicate_plain_folder(sandbox):
    base = ts.thread_states_dir()
    plain = base / 'task_1'
    marked = base / 'task_1 (current)'
    plain.mkdir(parents=True)
    marked.mkdir(parents=True)
    (plain / 'keep.txt').write_text('orig', encoding='utf-8')
    (marked / 'keep.txt').write_text('copy', encoding='utf-8')
    (marked / 'extra.txt').write_text('extra', encoding='utf-8')
    ts._clear_current_marker(base)
    assert not marked.exists()
    assert (plain / 'keep.txt').read_text(encoding='utf-8') == 'orig'
    assert (plain / 'extra.txt').read_text(encoding='utf-8') == 'extra'
    assert (plain / 'keep.txt (2)').read_text(encoding='utf-8') == 'copy'


def test_start_task_survives_duplicate_plain_folder(sandbox):
    base = ts.thread_states_dir()
    (base / 'task_1').mkdir(parents=True)
    (base / 'task_1 (current)').mkdir(parents=True)
    res = ts.archive_and_start_task(task='After duplicate', plan=PLAN_TEXT)
    assert res.get('ok')
    assert Path(res['task_dir']).name == 'task_2'
    assert not (base / 'task_1 (current)').exists()


# --- Runtime handoff: the run registry writes into a child journal ---------


def test_runtime_handoff_creates_a_journal_for_a_silent_child(sandbox):
    """A child that never wrote a journal still gets a readable outcome.

    A read-only brief or a crash before the first task_state_init leaves no
    file at all; the parent would then see an empty handoff channel.
    """
    res = ts.record_runtime_handoff(
        'child_thread_1', run_id='abc123', goal='Inspect the tree',
        status='done', stop_reason='completed', steps_used=7,
        summary='found 12 modules', retryable=True)

    assert res['ok'] is True
    assert res['wrote'] is True

    read = ts.read_task_state_at(res['path'])
    assert read['exists'] is True
    assert 'Inspect the tree' in read['sections']['task']
    assert 'Runtime outcome (run abc123)' in read['sections']['handoff']
    assert 'steps_used: 7' in read['sections']['handoff']
    assert 'found 12 modules' in read['sections']['handoff']


def test_runtime_handoff_records_a_failure_verdict(sandbox):
    """The paragraph answers the retry question without opening the code."""
    res = ts.record_runtime_handoff(
        'child_thread_2', run_id='dead01', status='failed',
        stop_reason='error', error_code='internal_error', steps_used=0,
        summary="TypeError: 'dict' object has no attribute 'steps'",
        retryable=False)

    handoff = ts.read_task_state_at(res['path'])['sections']['handoff']
    assert 'status: failed' in handoff
    assert 'error_code: internal_error' in handoff
    assert 'retryable: no' in handoff
    assert 'TypeError' in handoff


def test_runtime_handoff_keeps_what_the_child_wrote(sandbox):
    """The registry appends; it never replaces the child's own handoff."""
    ts.archive_and_start_task(task='Child task', plan=PLAN_TEXT)
    ts.update_task_state_section('handoff', 'CHILD-WROTE-THIS')

    res = ts.record_runtime_handoff(
        config.ACTIVE_THREAD_ID, run_id='run9', status='done',
        stop_reason='completed', steps_used=3, summary='ok')

    handoff = ts.read_task_state_at(res['path'])['sections']['handoff']
    assert 'CHILD-WROTE-THIS' in handoff
    assert 'Runtime outcome (run run9)' in handoff
    assert handoff.index('CHILD-WROTE-THIS') < handoff.index('Runtime outcome')


def test_runtime_handoff_is_idempotent_per_run(sandbox):
    """A second finish of the same run must not duplicate the paragraph."""
    first = ts.record_runtime_handoff('child_3', run_id='same1', status='done',
                                      stop_reason='completed', summary='ok')
    second = ts.record_runtime_handoff('child_3', run_id='same1', status='done',
                                       stop_reason='completed', summary='ok')

    assert first['wrote'] is True
    assert second['wrote'] is False
    assert second['reason'] == 'already recorded'
    handoff = ts.read_task_state_at(first['path'])['sections']['handoff']
    assert handoff.count('Runtime outcome (run same1)') == 1


def test_runtime_handoff_needs_a_thread(sandbox):
    res = ts.record_runtime_handoff('', run_id='x')

    assert res['ok'] is False
    assert res['wrote'] is False
    assert 'thread_id' in res['error']


# --- Thread id resolution is atomic per call ----------------------------

def test_thread_id_is_resolved_once_per_path(sandbox, monkeypatch):
    """A path must name one thread even if the global changes mid-call.

    Two resolutions of the live id within one call (folder first, file name
    later) can interleave with another step that republishes
    ``ACTIVE_THREAD_ID``: the folder would belong to one dialog and the file
    to the next. The id is therefore pinned before the base is chosen, and
    this test flips the global on every resolution attempt after the first.
    """
    calls = []
    real = ts.current_thread_id

    def flaky(thread_id=None):
        calls.append(thread_id)
        # A concurrent step publishes its own thread after the first lookup.
        if len(calls) > 1:
            config.ACTIVE_THREAD_ID = "test_thread_other"
        return real(thread_id)

    monkeypatch.setattr(ts, "current_thread_id", flaky)
    path = ts.task_state_path()

    assert sum(1 for arg in calls if not arg) == 1
    assert path.name == "TASK_STATE__test_thread_123.md"


def test_thread_id_is_resolved_once_per_write(sandbox, monkeypatch):
    """Folder, file name and result payload must all name the same thread."""
    calls = []
    real = ts.current_thread_id

    def flaky(thread_id=None):
        calls.append(thread_id)
        if len(calls) > 1:
            config.ACTIVE_THREAD_ID = "test_thread_other"
        return real(thread_id)

    monkeypatch.setattr(ts, "current_thread_id", flaky)
    res = ts.archive_and_start_task(task="Atomic T", plan=PLAN_TEXT)

    assert res.get("ok"), res
    # The live global is consulted ONCE; every later lookup carries the id
    # explicitly, so the concurrent flip cannot reach any of them.
    assert sum(1 for arg in calls if not arg) == 1
    assert res["thread_id"] == "test_thread_123"
    assert Path(res["path"]).name == "TASK_STATE__test_thread_123.md"
    # The per-task folder sits under the SAME thread the file belongs to.
    assert "/test_thread_123/" in res["task_dir"]


def test_section_write_never_crosses_threads(sandbox, monkeypatch):
    """A read-modify-write cycle stays inside the thread it started in."""
    ts.archive_and_start_task(task="Cross T", plan=PLAN_TEXT)
    before = ts.read_task_state()
    calls = []
    real = ts.current_thread_id

    def flaky(thread_id=None):
        calls.append(thread_id)
        if len(calls) > 1:
            config.ACTIVE_THREAD_ID = "test_thread_other"
        return real(thread_id)

    monkeypatch.setattr(ts, "current_thread_id", flaky)
    res = ts.update_task_state_section("handoff", "facts after flip")

    assert res.get("ok"), res
    assert sum(1 for arg in calls if not arg) == 1
    assert res["thread_id"] == "test_thread_123"
    after = ts.read_task_state_at(before["path"])
    assert after["sections"]["handoff"] == "facts after flip"


def test_step_marking_never_crosses_threads(sandbox, monkeypatch):
    """Marking a step keeps Progress and Plan in the originating journal."""
    ts.archive_and_start_task(task="Step T", plan=PLAN_TEXT)
    calls = []
    real = ts.current_thread_id

    def flaky(thread_id=None):
        calls.append(thread_id)
        if len(calls) > 1:
            config.ACTIVE_THREAD_ID = "test_thread_other"
        return real(thread_id)

    monkeypatch.setattr(ts, "current_thread_id", flaky)
    res = ts.update_plan_step_status("step_1", status="done",
                                     verification="tests: ok", result="layers")

    assert res.get("ok"), res
    assert sum(1 for arg in calls if not arg) == 1
    assert res["thread_id"] == "test_thread_123"
    journal = ts.read_task_state_at(res["path"])
    assert journal["sections"]["progress"].count("[x]") == 1


def test_context_injection_keeps_task_history_under_pressure(sandbox):
    """The completed-task record must not be what the cap drops first.

    The active sections are budgeted to 7300 characters together, which used
    to leave the history slice 47-164 characters of the 8000 character block:
    a finished task was effectively invisible to the next one. The active part
    is cut now, and the history keeps its own reserve.
    """
    ts.archive_and_start_task(task='First task', plan=PLAN_TEXT)
    ts.update_plan_step_status('step_1', status='done', verification='t1 passed')
    ts.update_plan_step_status('step_2', status='done', verification='t2 passed')
    # Start the second task: the first one moves into Recent Task History.
    ts.archive_and_start_task(task='Second task', plan=PLAN_TEXT)
    # The raw journal keeps the archive under its own heading; the injected
    # block renames it to "Recent Task History".
    assert 'Task History' in (ts.read_task_state()['content'])

    # Saturate every active section so the raw body far exceeds the cap.
    ts.update_task_state_section('handoff', 'H' * 4000)
    ts.update_task_state_section('analysis', 'A' * 3000)
    ts.update_task_state_section('architecture', 'R' * 3000)
    ts.update_plan_step_status('step_1', status='in_progress', context='C' * 3000)

    block = ts.task_state_for_context()
    assert block is not None
    assert len(block) <= ts.MAX_STATE_CHARS + 25
    # The active part was cut, the history survived.
    assert '## Recent Task History' in block
    assert 'First task' in block
    assert '... [truncated]' in block


def test_clamp_text_tail_keeps_heading_and_newest_records():
    """The tail clamp keeps the section heading and the END of the body."""
    text = '## Recent Task History\n' + 'OLD-' * 100 + 'NEWEST-MARKER'
    out = ts._clamp_text_tail(text, 200)
    assert len(out) <= 200
    assert out.startswith('## Recent Task History')
    assert 'NEWEST-MARKER' in out
    assert 'OLD-' * 100 not in out
    # A value that already fits is returned untouched.
    short = '## Recent Task History\n- one entry'
    assert ts._clamp_text_tail(short, 200) == short
