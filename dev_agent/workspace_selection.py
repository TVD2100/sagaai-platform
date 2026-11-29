# DevAgent Universal Developer - the empty-state folder-selection rules.
#
# A fresh dialog has no chosen folder: the live state points at a technical
# placeholder (``config.NEUTRAL_ROOT``) that belongs to the platform runtime.
# That path is not a project. Accepting it as a workspace answers "ok" while
# the workspace guard keeps every file tool blocked, so the caller cannot tell
# a real selection from the placeholder and repeats the pair indefinitely.
#
# The rules live here, apart from the workspace layer that applies them, so the
# selection contract stays one small module and the workspace layer keeps its
# structural budget.

from __future__ import annotations

from pathlib import Path
from typing import Any, Dict, Optional

from . import config

#: Error code of a refused attempt to select the empty-state placeholder.
NEUTRAL_REJECTION_CODE = "neutral_not_a_workspace"


def neutral_root() -> Optional[Path]:
    """Return the resolved neutral (empty-state) root, or None if unavailable."""
    try:
        return Path(config.NEUTRAL_ROOT).expanduser().resolve()
    except (OSError, RuntimeError):
        return None


def apps_dir() -> str:
    """Return the folder new projects of this installation are created in."""
    try:
        install = Path(config.INSTALL_ROOT).expanduser().resolve()
    except (OSError, RuntimeError):
        return "the installation's apps/ folder"
    return str(install / "apps")


def is_neutral_path(path) -> bool:
    """True when *path* is the neutral root or lies inside it.

    The neutral root is the technical placeholder of the empty state ("no
    folder chosen yet"), never a project: everything below it belongs to the
    platform runtime, so neither a project nor a single file may live there.
    """
    neutral = neutral_root()
    if neutral is None:
        return False
    try:
        resolved = Path(path).expanduser().resolve()
    except (OSError, RuntimeError):
        return False
    return resolved == neutral or neutral in resolved.parents


def describe_empty_state(result: Dict[str, Any]) -> None:
    """Label the placeholder in a ``current_workspace`` answer, in place.

    ``root`` keeps the placeholder path for the UI, so the answer must say
    separately what that path is, where a new project belongs, and how to
    leave the empty state: a real folder is selected through
    ``set_workspace`` (which creates it, a new project included), and no file
    operation runs before that.
    """
    neutral = neutral_root()
    if neutral is not None:
        result["neutral_root"] = str(neutral)
    result["apps_dir"] = apps_dir()
    result["hint"] = (
        "No workspace selected yet: this dialog has no chosen folder, and "
        "'root' is the empty-state placeholder - set_workspace refuses it. "
        "Ask the user which project to work in (show list_recent_workspaces), "
        "then call set_workspace: it creates the folder, a new project under "
        "apps_dir included. Run no file operation before that."
    )


def neutral_rejection(path) -> Dict[str, Any]:
    """Build the refusal returned when a caller tries to select the placeholder.

    The refusal is explicit rather than a silent no-op: the empty state
    answers every file tool with ``workspace_not_selected``, so a caller that
    was told "ok" for this very folder could only repeat the pair forever.
    """
    return {
        "ok": False,
        "error_code": NEUTRAL_REJECTION_CODE,
        "error": (
            f"'{path}' is the empty-state placeholder, not a project folder: "
            "no workspace can be selected there, and every file tool stays "
            "blocked. The folder belongs to the platform runtime."
        ),
        "suggestion": (
            "Call set_workspace with the folder the user wants to work in: an "
            "absolute path to the project, or "
            f"{apps_dir()}/<name> for a new project. set_workspace creates "
            "that folder itself, so no separate mkdir step is needed."
        ),
    }


# SPDX-FileCopyrightText: 2026 SagaAI Platform, Deinekin T.V.
# SPDX-License-Identifier: PolyForm-Noncommercial-1.0.0
