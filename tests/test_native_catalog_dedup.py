# -*- coding: utf-8 -*-
"""The tool catalog must not be paid for twice on the native channel.

A provider that accepts a ``tools`` array receives every description in
``tools[].description``. Repeating the same text in the system prompt doubles
the largest block of the prompt for no information; the prompt keeps names and
one-line purposes, the schema carries the arguments. A provider on the text
protocol has no schema, so it keeps the full block - the prompt is the only
description it gets.
"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))


SLUG = "dev_agent"


# ─── Catalog block forms ────────────────────────────────────────────────────


def test_the_short_block_keeps_every_tool_name():
    """A tool missing from the list does not exist for the model."""
    from core.orchestrator_tools import (
        build_tool_catalog,
        render_available_tool_names_block,
    )

    names = [t["name"] for t in build_tool_catalog(SLUG)]
    block = render_available_tool_names_block(SLUG)
    missing = [n for n in names if f"`{n}`" not in block]
    assert missing == [], f"the short block dropped: {missing}"


def test_the_short_block_states_where_the_arguments_live():
    """Without this sentence the model guesses parameter names."""
    from core.orchestrator_tools import render_available_tool_names_block

    block = render_available_tool_names_block(SLUG).lower()
    assert "function schema" in block
    assert "argument names" in block


def test_the_short_block_keeps_the_call_format_rule():
    """The one supported format survives the shortening."""
    from core.orchestrator_tools import render_available_tool_names_block

    block = render_available_tool_names_block(SLUG)
    assert "## Available tools" in block
    assert "fenced JSON" in block


def test_the_short_block_is_much_smaller():
    """The point of the change: at least half of the block is repetition."""
    from core.orchestrator_tools import (
        render_available_tool_names_block,
        render_available_tools_block,
    )

    full = render_available_tools_block(SLUG)
    short = render_available_tool_names_block(SLUG)
    assert len(short) < len(full) * 0.6, (len(short), len(full))
    # And it is still a catalog, not an empty stub.
    assert short.count("\n- `") == full.count("\n- `")


def test_a_short_purpose_is_one_sentence():
    """The purpose answers "which tool", not "how to call it"."""
    from core.orchestrator_tools import _short_purpose

    desc = "First sentence here. Second sentence with the whole argument list."
    assert _short_purpose(desc) == "First sentence here."


def test_a_long_purpose_is_cut_at_a_word_boundary():
    """A hard character cut would end in half a word."""
    from core.orchestrator_tools import _short_purpose

    purpose = _short_purpose("word " * 100, limit=20)
    assert purpose.endswith(" ...")
    assert len(purpose) <= 24
    assert not purpose[:-4].endswith(" ")


# ─── Channel selection ─────────────────────────────────────────────────────


def test_the_prompt_carries_the_full_block_without_the_native_channel(monkeypatch):
    """A text-protocol provider gets everything in the prompt."""
    from core import orchestrator_prompt as op

    monkeypatch.setattr(op, "_native_channel_active", lambda slug: False)
    prompt = op._extend_prompt_with_tools_impl("BASE", SLUG)

    assert "The argument names and types of every tool below" not in prompt
    # A full description runs past the one-sentence purpose.
    assert "Apply surgical text replacements to a file. Args: path, edits" in prompt


def test_the_prompt_carries_the_short_block_on_the_native_channel(monkeypatch):
    """The schema already carries the descriptions on that channel."""
    from core import orchestrator_prompt as op

    monkeypatch.setattr(op, "_native_channel_active", lambda slug: True)
    prompt = op._extend_prompt_with_tools_impl("BASE", SLUG)

    assert "The argument names and types of every tool below" in prompt
    assert "Apply surgical text replacements to a file. Args: path, edits" not in prompt
    assert "`apply_patch`" in prompt


def test_channel_detection_follows_the_provider_declaration(monkeypatch):
    """The prompt and the wire read the same declaration."""
    from core import orchestrator_prompt as op

    monkeypatch.setattr(op, "get_orchestrator",
                        lambda slug: {"config": {"strong_service": "svc",
                                                 "strong_model": "m-1"}})
    monkeypatch.setattr(op, "_get_services",
                        lambda: {"svc": {"native_tools_models": ["m-"]}})
    assert op._native_channel_active(SLUG) is True

    monkeypatch.setattr(op, "_get_services", lambda: {"svc": {}})
    assert op._native_channel_active(SLUG) is False


def test_channel_detection_is_off_for_an_unknown_orchestrator(monkeypatch):
    """No orchestrator means no model, and the prompt keeps the safe form."""
    from core import orchestrator_prompt as op

    monkeypatch.setattr(op, "get_orchestrator", lambda slug: None)
    assert op._native_channel_active(SLUG) is False


# ─── Native specs ──────────────────────────────────────────────────────────


def _native_specs(monkeypatch, disabled=()):
    from core import orchestrator_payload as payload

    monkeypatch.setattr(payload, "_disabled_tools", lambda slug: set(disabled))
    services = {"svc": {"native_tools_models": ["m-"]}}
    return payload.native_tool_specs(SLUG, "svc", "m-1", lambda: services)


def test_native_specs_are_empty_without_the_declaration(monkeypatch):
    """A provider on the text protocol receives no tools at all."""
    from core import orchestrator_payload as payload

    specs = payload.native_tool_specs(SLUG, "svc", "other",
                                      lambda: {"svc": {}})
    assert specs == []


def test_native_specs_carry_argument_names(monkeypatch):
    """The 49 tools outside the hand-written map are not sent bare."""
    specs = _native_specs(monkeypatch)
    by_name = {s["name"]: s for s in specs}

    assert by_name["read_file"]["parameters"]["properties"], "read_file is bare"
    assert "path" in by_name["read_file"]["parameters"]["properties"]
    assert by_name["read_file"]["parameters"]["required"] == ["path"]
    # The workspace and code-search tools live on the agent, not the executor.
    assert "query" in by_name["search_in_files"]["parameters"]["properties"]
    assert "path" in by_name["set_workspace"]["parameters"]["properties"]


def test_native_specs_respect_the_hand_written_map(monkeypatch):
    """The curated map wins over a signature where the two disagree."""
    specs = _native_specs(monkeypatch)
    by_name = {s["name"]: s for s in specs}
    # task_state_mark_step has a large signature; the curated map names what
    # the model may actually send.
    props = by_name["task_state_mark_step"]["parameters"]["properties"]
    assert "step_id" in props
    assert "status" in props


def test_native_specs_drop_disabled_tools(monkeypatch):
    """A tool the dispatcher refuses must not be offered on the wire."""
    specs = _native_specs(monkeypatch, disabled={"read_file"})
    names = [s["name"] for s in specs]
    assert "read_file" not in names
    assert "list_files" in names


def test_native_specs_follow_the_disabled_alias(monkeypatch):
    """Disabling the legacy name must drop the canonical tool as well."""
    specs = _native_specs(monkeypatch, disabled={"list_skills"})
    names = [s["name"] for s in specs]
    assert "list_assistants" not in names


def test_every_tool_with_arguments_declares_them(monkeypatch):
    """No tool with parameters reaches the provider with an empty schema.

    A tool that genuinely takes no argument declares an empty object on
    purpose; the guard is the opposite one - a tool that DOES take arguments
    must never be sent bare, because the model then has to guess the names.
    The second half pins the bare set, so a new argument-free tool is a
    deliberate addition and not an accident.
    """
    from core import orchestrator_payload as payload
    from core.api_native_tools import build_native_tool_specs
    from core.orchestrator_tools import build_tool_catalog
    from dev_agent.tool_catalog_data import WORKSPACE_TOOL_ARGS

    entries = build_tool_catalog(SLUG, disabled=set())
    args_map = payload._signature_arg_specs(entries)
    args_map.update(WORKSPACE_TOOL_ARGS)
    specs = build_native_tool_specs(entries, args_map)

    declared = {s["name"] for s in specs if s["parameters"]["properties"]}
    expected = {n for n, spec in args_map.items()
                if spec.get("required") or spec.get("optional")}
    missing = sorted(n for n in expected if n in {s["name"] for s in specs}
                     and n not in declared)
    assert missing == [], f"tools with arguments sent bare: {missing}"

    bare = sorted(s["name"] for s in specs if not s["parameters"]["properties"])
    assert bare == ["assess_workspace", "build_project_map", "current_datetime",
                    "current_install", "current_workspace", "list_assistants",
                    "list_connections", "list_connector_services",
                    "list_instructions", "list_orchestrators",
                    "list_personal_memory", "list_rag_bases",
                    "list_recent_workspaces", "list_skills_library",
                    "list_snapshots", "list_thread_files", "memory_status",
                    "scan_folder", "task_state_clear"], bare
