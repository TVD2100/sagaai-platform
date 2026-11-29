"""Contract guards for the tool catalogs and their argument specs.

The model READS a catalog description, the dispatcher ENFORCES an argument
spec, and the two drift apart silently: a tool gains an argument the
description never mentions (the model will not send it), or the description
advertises a name the validator refuses (every call fails with unknown_args).

The platform has three declarations that must agree:
  - ``TOOL_CATALOG`` (core tools: files, run, web, skills, ...);
  - ``WORKSPACE_TOOL_CATALOG`` (workspace, orchestrator, connector, memory);
  - ``WORKSPACE_TOOL_ARGS`` (the enforced argument specs) plus the small
    ``_ARGS_ALLOWED_NAMES`` map of the core tools that do have a spec.

The guards below compare them on every run, so drift becomes a test failure
instead of a runtime refusal in the middle of a task. The names of the
delegation tools live outside both catalogs on purpose - they are executed by
the agent loop rather than by dispatch - so they count as a declared group.
"""

import re

from dev_agent.tool_catalog_data import WORKSPACE_TOOL_ARGS, WORKSPACE_TOOL_CATALOG
from dev_agent.tools.args import _ARGS_ALLOWED_NAMES
from dev_agent.tools.catalog import TOOL_CATALOG


def _core() -> dict:
    """Return the core tool catalog as a name -> description mapping."""
    return {entry["name"]: entry["desc"] for entry in TOOL_CATALOG}


def _workspace() -> dict:
    """Return the workspace tool catalog as a name -> description mapping."""
    return {entry["name"]: entry["desc"] for entry in WORKSPACE_TOOL_CATALOG}


def _delegation_names() -> set:
    """Return the tools the agent loop executes instead of dispatch."""
    from dev_agent.universal_agent import DELEGATION_TOOL_NAMES

    return set(DELEGATION_TOOL_NAMES)


def _mentions(desc: str, name: str) -> bool:
    """Return whether *name* appears in *desc* as a standalone token.

    The boundaries ignore a leading underscore so that a private helper name
    (``_apps_dir_hint``) does not satisfy a search for ``apps_dir``, while a
    punctuation-delimited argument (``[offset]``) still does.
    """
    pattern = r"(?<![a-z0-9_])" + re.escape(name) + r"(?![a-z0-9_])"
    return re.search(pattern, desc) is not None


def test_the_two_catalogs_do_not_overlap():
    """A name in both catalogs would be described twice and dispatched once."""
    both = sorted(set(_core()) & set(_workspace()))
    assert both == [], f"tools listed in both catalogs: {both}"


def test_every_workspace_tool_has_an_argument_spec():
    """A catalog entry without a spec is validated by nobody."""
    missing = sorted(set(_workspace()) - set(WORKSPACE_TOOL_ARGS))
    assert missing == [], f"tools documented but not validated: {missing}"


def test_every_argument_spec_belongs_to_a_known_tool():
    """An orphan spec means a rename left the old contract behind."""
    declared = set(_workspace()) | _delegation_names()
    orphans = sorted(set(WORKSPACE_TOOL_ARGS) - declared)
    assert orphans == [], f"argument specs of unknown tools: {orphans}"


def test_every_accepted_workspace_argument_is_named_in_its_description():
    """The model cannot send an argument the description never mentions."""
    gaps = []
    for name, desc in _workspace().items():
        spec = WORKSPACE_TOOL_ARGS.get(name)
        if not spec:
            continue
        for arg in sorted(spec["required"] | spec["optional"]):
            if not _mentions(desc, arg):
                gaps.append(f"{name}.{arg}")
    assert gaps == [], f"accepted but undocumented arguments: {gaps}"


def test_every_allowed_core_argument_is_named_in_its_description():
    """The core allow-list must describe exactly what it accepts."""
    gaps = []
    for name, allowed in _ARGS_ALLOWED_NAMES.items():
        desc = _core().get(name)
        assert desc is not None, f"allow-list names an unknown tool: {name}"
        for arg in sorted(allowed):
            if not _mentions(desc, arg):
                gaps.append(f"{name}.{arg}")
    assert gaps == [], f"accepted but undocumented arguments: {gaps}"


def test_no_description_claims_no_args_while_a_spec_requires_one():
    """'No args' is an instruction the model follows; it must be true."""
    lying = []
    for name, desc in _workspace().items():
        spec = WORKSPACE_TOOL_ARGS.get(name) or {}
        if "No args" in desc and spec.get("required"):
            lying.append(name)
    for name in _ARGS_ALLOWED_NAMES:
        if "No args" in _core()[name]:
            lying.append(name)
    assert lying == [], f"descriptions promise no arguments: {lying}"


def test_required_and_optional_names_never_overlap():
    """A name in both sets is required by one check and optional by another."""
    broken = []
    for name, spec in WORKSPACE_TOOL_ARGS.items():
        overlap = spec["required"] & spec["optional"]
        if overlap:
            broken.append(f"{name}: {sorted(overlap)}")
    assert broken == [], f"arguments declared twice: {broken}"


def test_apply_patch_documents_the_fuzzy_boundary():
    """The fuzzy match is what the model relies on after a failed exact anchor."""
    desc = _core()["apply_patch"]
    assert "fuzzy" in desc, desc
    assert "occurrence" in desc, desc


def test_write_project_map_documents_the_mapping_type():
    """A plain string is the mistake the description has to prevent.

    The assertion checks the CONTRACT, not the wording: the argument is named,
    its value is described as a mapping, and the bare-string mistake is called
    out explicitly, because that is the failure the description exists to stop.
    """
    desc = _workspace()["write_project_map"]
    assert "responsibilities" in desc, desc
    assert "mapping" in desc, desc
    assert "one-line role" in desc, desc
    assert "bare string" in desc, desc
