# -*- coding: utf-8 -*-
"""tests/test_system_prompt_subagents.py - the subagent rules of the shipped prompt.

The prompt is the only place where the delegation contract is explained to the
model, so a silently dropped rule turns into a runtime failure that no code
test can catch: the model simply stops checking its children. These tests pin
the version header and each rule by a phrase that carries its meaning.
"""
from __future__ import annotations

from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
PROMPT = ROOT / "dev_agent" / "system_prompt.md"


def _text() -> str:
    """Return the shipped system prompt."""
    return PROMPT.read_text(encoding="utf-8")


def test_header_carries_the_version():
    assert _text().startswith("# DevAgent - System Prompt (v3.37)")


def test_a_new_project_folder_is_created_by_set_workspace():
    """The sandbox cannot create the folder, so the prompt must not try.

    In the empty state writes are confined to the neutral placeholder: a
    shell step that creates the project folder fails with a permission
    error, which reads as "there is nowhere to build" instead of "wrong
    tool". The prompt names ``set_workspace`` as the step that makes the
    folder and forbids the shell detour.
    """
    text = _text()

    assert "NEVER create the project folder itself through `run_code`" in text
    assert "Operation not permitted" in text
    assert "neutral_not_a_workspace" in text


def test_a_child_has_no_confirmation_button():
    """A refused gate inside a child is a tool error, not a waiting dialog.

    The child cannot reach the Allow button, so the prompt must tell it to
    reshape the operation or report the blocker instead of retrying.
    """
    text = _text()

    assert "A **delegated subagent has no such button**" in text
    assert "`confirmation_required` as a normal" in text
    assert "It must not loop on the" in text


def test_the_prompt_matches_the_command_rules():
    """The command policy in the prompt names what the scanner allows.

    An outdated list pushed the model into creating wrapper scripts just to
    dodge a gate that no longer existed for those commands.
    """
    text = _text()

    assert "dangerous.py v3.2" in text
    assert "The **list form is what makes this safe**" in text
    assert "`shell=True` is still treated as dangerous" in text


def test_a_subagent_does_not_ask_for_plan_approval():
    """Nobody can approve a plan inside a child run - it must not wait."""
    text = _text()

    assert "Subagent exception to the approval gate" in text
    assert "`parent_run_id` is not empty" in text
    assert "task_state_init" in text


def test_the_exception_keeps_the_other_gates():
    """Autonomy inside a child covers the plan gate only, not every gate."""
    text = _text()
    start = text.index("Subagent exception to the approval gate")
    block = text[start:start + 1200]

    assert "manual-mode staging" in block
    assert "dangerous-command confirmations" in block
    assert "§15" in block


def test_a_subagent_never_waits_for_a_confirmation():
    """A blocked child must rewrite or report, never retry the same call."""
    text = _text()

    assert "A subagent never waits for a confirmation" in text
    assert "confirmation_required" in text
    assert "pending" in text


def test_the_tools_section_documents_background_runs():
    """Background launch, the notice marker and the status check."""
    text = _text()

    assert "**Background subagents.**" in text
    assert "`spawn_agent(..., background=true)`" in text
    assert "[SUBAGENT_NOTICE:<run_id>:<status>]" in text
    assert "subagent_status" in text


def test_unfinished_states_are_named_and_resumed():
    """Stopping states must be spelled out, each paired with a resume path."""
    text = _text()

    for state in ("awaiting_input", "error", "timeout", "max_steps"):
        assert state in text, state
    assert "read_subagent_state(run_id=...)" in text
    assert "resume_subagent(run_id=..., request={" in text
    assert "omit `request`" in text


def test_the_resume_chain_is_capped():
    """Two resumes, then escalation - the third is refused by the limit."""
    text = _text()

    assert "After two resumes" in text
    assert "chain limit" in text


def test_claims_about_earlier_dialogs_need_a_search():
    """Memory alone is not evidence, and a blocked payload is not retried."""
    text = _text()

    assert "**Claims about earlier dialogs.**" in text
    assert "search_in_threads" in text
    assert "sanitized_required" in text
    assert "switch to another tool" in text


def test_the_approval_gate_itself_is_unchanged_for_top_level_dialogs():
    """The exception must not weaken the gate the user relies on."""
    text = _text()
    start = text.index("**CRITICAL - approval gate:**")
    block = text[start:start + 1600]

    assert "MUST NOT write, edit, or modify any file" in block
    assert "Stage 1 item 3" in block
    assert "loop_status" in block


def test_a_nontrivial_change_starts_with_a_survey_and_a_spec():
    """The analysis cycle must be the default, not a remembered habit."""
    text = _text()

    assert "Analysis before the plan (existing project)" in text
    assert "`spawn_agent(background=true)` children in ONE" in text
    assert "**Swarm survey.**" in text
    assert "never receives write access" in text
    for step in ("**Architecture.**", "**Spec.**", "**Plan.**", "**Spec check.**"):
        assert step in text, step
    assert ".dev_agent/scratch/task_spec.md" in text
    assert "<task_dir>/spec.md" not in text
    assert "is fixed or reported, never silently accepted" in text


def test_linters_run_before_the_test_tiers():
    """The project's own linters gate the change before the slow tests."""
    text = _text()

    assert "**Tier 0 - Linters on touched files.**" in text
    assert text.index("Tier 0 - Linters") < text.index("Tier 1 - Targeted")
    assert "the project's config is the only authority" in text
    assert "not suppressed" in text
    assert "pre-existing findings are reported separately" in text


def test_every_step_lints_before_it_tests():
    """A lint fix after a green run would force the regression to be repeated."""
    text = _text()

    stage2 = text[text.index("### Stage 2 - Execution"):text.index("### Stage 3 - Completion")]
    lint_at = stage2.index("**Lint the touched files right now, before any test.**")
    test_at = stage2.index("Test the step before moving on")
    assert lint_at < test_at, "Stage 2 must lint a step before testing it"
    assert "IMMEDIATELY after each batch" in text
    assert text.index("IMMEDIATELY after each batch") < text.index("Tier 1 - Targeted")
    assert "**Lint first, then test after code changes:**" in text


def test_an_approved_series_keeps_running():
    """A series approval covers every item, and its map survives archiving."""
    text = _text()

    assert "**Approved series.**" in text
    assert "the approval covers every item, not just the first" in text
    assert "that report is interim" in text
    assert "<task_dir>/series.md" in text
    assert "`task_state_clear` archives the journal" in text


def test_the_prompt_stays_one_managed_file():
    """The shipped prompt is the single source of truth for the built-in agent."""
    assert PROMPT.is_file()
    assert PROMPT.stat().st_size > 60_000
# SPDX-FileCopyrightText: 2026 SagaAI Platform, Deinekin T.V.
# SPDX-License-Identifier: PolyForm-Noncommercial-1.0.0
