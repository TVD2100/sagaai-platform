"""Hints that turn a missing directory into the next step.

``apps/`` belongs to the installation, not to the active workspace, so a
lookup there fails whenever the workspace is a project elsewhere. Naming the
real folder and the tool that reports it keeps the caller from guessing.
"""
from __future__ import annotations

from pathlib import Path
from typing import Any, Dict


def missing_dir_error(subdir: str, cfg: Any) -> Dict[str, Any]:
    """Build the refusal of a directory lookup, naming where projects live.

    Any path other than the installation's ``apps/`` gets the plain
    "Directory not found": the workspace root is the right place for it, so
    there is nothing to explain. For ``apps/`` the answer names the real
    folder and the tools that reach it, because that folder belongs to the
    installation and a lookup there fails whenever the workspace is a project
    elsewhere.
    """
    error = f"Directory not found: {subdir}" + _apps_dir_hint(subdir, cfg)
    return {"ok": False, "error": error}


def _apps_dir_hint(subdir: str, cfg: Any) -> str:
    """Return the explanation for a missing ``apps/`` folder, or an empty string."""
    first = str(subdir or "").replace("\\", "/").strip("/").split("/")[0]
    if first != "apps":
        return ""
    install_apps = Path(cfg.INSTALL_ROOT) / "apps"
    try:
        if (Path(cfg.PROJECT_ROOT) / first).resolve() == install_apps.resolve():
            return ""
    except (OSError, ValueError):
        pass
    return (
        f" Projects of this installation live in {install_apps}, not in the "
        "active workspace. Read that folder with current_install()['apps_dir'] "
        "and open a project with set_workspace(<apps_dir>/<name>)."
    )
# SPDX-FileCopyrightText: 2026 SagaAI Platform, Deinekin T.V.
# SPDX-License-Identifier: PolyForm-Noncommercial-1.0.0
