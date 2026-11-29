# -*- coding: utf-8 -*-
"""test_arg_envelope_normalization.py - recoverable argument shapes.

Two shapes reach the dispatcher from real emissions and both used to be
refused as naming mistakes although the call itself was correct: parameters
wrapped in one extra level (``{"args": {...}}``), and a structured parameter
sent as the JSON text of its value instead of the value itself. The tests pin
the recovery AND its limits - a tool that really declares an ``args``
parameter keeps it, and an ordinary string parameter is never decoded.
"""

import pytest

from dev_agent import config
from dev_agent.tool_executor import ToolExecutor
from dev_agent.tool_validation import validate_tool_call
from dev_agent.tools.args import (
    _signature_names,
    coerce_structured_args,
    unwrap_arg_envelope,
)
from dev_agent.universal_agent import UniversalDevAgent


@pytest.fixture
def sandbox(tmp_path, monkeypatch):
    """Redirect DevAgent state into a temp project folder."""
    root = tmp_path / "proj"
    (root / "src").mkdir(parents=True)
    monkeypatch.setattr(config, "PROJECT_ROOT", root)
    monkeypatch.setattr(config, "PROJECT_MAP_FILE", root / "PROJECT_MAP.md")
    monkeypatch.setattr(config, "BACKUPS_DIR", root / "dev_agent" / "backups")
    monkeypatch.setattr(config, "WORKSPACE_DIR", root / "dev_agent" / "workspace")
    monkeypatch.setattr(config, "CHANGELOG_FILE", root / "CHANGELOG.md")
    monkeypatch.setattr(config, "PROTECTED_FILES", ())
    config.ensure_runtime_dirs()
    (root / "notes.txt").write_text("alpha\nbeta\n", encoding="utf-8")
    return root


def test_dispatched_apply_patch_with_envelope_is_applied(sandbox):
    """The exact shape that was refused: parameters under an 'args' key."""
    target = sandbox / "notes.txt"
    target.write_text("alpha\nbeta\n", encoding="utf-8")
    te = ToolExecutor()
    res = te.dispatch("apply_patch", {
        "args": {
            "path": "notes.txt",
            "edits": [{"old": "alpha", "new": "gamma"}],
        },
        "note": "envelope",
    })
    assert res.get("ok"), res
    assert res.get("applied") is True, res
    assert "gamma" in target.read_text(encoding="utf-8")


def test_unknown_name_inside_envelope_is_still_reported(sandbox):
    """Flattening the envelope must not silence a genuinely wrong name."""
    te = ToolExecutor()
    res = te.dispatch("read_file", {"args": {"path": "notes.txt", "bogus": 1}})
    assert res.get("ok") is False
    assert res.get("unknown_args") == ["bogus"]
    assert "Usage:" in res.get("suggestion", "")


def test_validation_accepts_enveloped_catalog_call():
    """validate_tool_call runs BEFORE dispatch, so it must flatten too."""
    refusal = validate_tool_call(
        "read_document", {"args": {"path": "notes.txt"}}, "dev_agent")
    assert refusal is None


def test_validation_rejects_envelope_with_unknown_inner_name():
    """Only catalog tools are checked by name at this layer."""
    refusal = validate_tool_call(
        "write_project_map",
        {"args": {"responsibilities": {"a.py": "entry"}, "bogus": 1}},
        "dev_agent")
    assert refusal is not None
    assert refusal.get("unknown_args") == ["bogus"]


def test_envelope_is_kept_when_the_tool_declares_that_parameter():
    """A genuine 'args' parameter is not an envelope."""

    def tool(args: dict) -> dict:
        return args

    payload = {"args": {"inner": 1}}
    assert unwrap_arg_envelope(payload, _signature_names(tool)) == payload


def test_envelope_is_flattened_without_a_known_signature():
    payload = {"args": {"inner": 1}, "other": 2}
    assert unwrap_arg_envelope(payload, None) == {"inner": 1, "other": 2}


def test_structured_parameter_sent_as_json_text_is_decoded():
    def tool(responsibilities: dict) -> dict:
        return responsibilities

    args = coerce_structured_args(tool, {"responsibilities": '{"a.py": "entry point"}'})
    assert args["responsibilities"] == {"a.py": "entry point"}


def test_list_parameter_sent_as_json_text_is_decoded():
    def tool(items: list) -> list:
        return items

    args = coerce_structured_args(tool, {"items": '["a", "b"]'})
    assert args["items"] == ["a", "b"]


def test_plain_string_parameter_is_never_decoded():
    """A string that happens to contain JSON stays a string."""

    def tool(content: str) -> str:
        return content

    payload = '{"a": 1}'
    args = coerce_structured_args(tool, {"content": payload})
    assert args["content"] == payload


def test_write_project_map_accepts_json_text_responsibilities(sandbox):
    """The shape that raised AttributeError: the mapping as JSON TEXT."""
    (sandbox / "game.js").write_text("// rules\n", encoding="utf-8")
    (sandbox / "ui.js").write_text("// dom\n", encoding="utf-8")
    agent = UniversalDevAgent()
    res = agent.dispatch(
        "write_project_map",
        {"responsibilities": '{"game.js": "rules", "ui.js": "dom"}'})
    assert res.get("ok"), res
    text = (sandbox / "PROJECT_MAP.md").read_text(encoding="utf-8")
    assert "rules" in text and "dom" in text


def test_write_project_map_reports_a_non_mapping_structurally(sandbox):
    """A wrong type must be answered, not raised as an internal error."""
    agent = UniversalDevAgent()
    res = agent.dispatch("write_project_map", {"responsibilities": 42})
    assert res.get("ok") is False
    assert "responsibilities" in res.get("error", "")
    assert res.get("suggestion")
    assert not res.get("tool_raised_exception")


def test_unparseable_text_is_left_for_the_tool_to_report():
    def tool(responsibilities: dict) -> dict:
        return responsibilities

    args = coerce_structured_args(tool, {"responsibilities": "{not json"})
    assert args["responsibilities"] == "{not json"
