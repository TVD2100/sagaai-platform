"""Which files a sandboxed run may read, and which stay closed.

The filtered environment hides the provider keys from a child, but the files
that hold them sit on the same disk. These tests pin the list that closes them,
including the two shapes that used to slip through: the platform's key folder
outside the data directory, and a run whose workspace is the installation
itself.
"""
from __future__ import annotations

from pathlib import Path

import pytest

from core.sandbox.providers import seatbelt


@pytest.fixture()
def install(tmp_path, monkeypatch):
    """A data directory with the stores a run must not read."""
    data = tmp_path / "install"
    data.mkdir()
    (data / "sagaai.db").write_bytes(b"SQLite format 3\x00")
    (data / "sagaai.db-wal").write_bytes(b"wal")
    for name in ("personal", "connectors", "keys"):
        (data / name).mkdir()
        (data / name / "secret.txt").write_text("token", encoding="utf-8")
    # Readable content: the code tree the run is asked to work with.
    (data / "core").mkdir()
    (data / "core" / "app.py").write_text("print('hi')\n", encoding="utf-8")
    monkeypatch.setattr("core.paths.DATA_DIR", str(data))
    return data


@pytest.fixture()
def home(tmp_path, monkeypatch):
    """A home directory carrying the platform's own key folder."""
    home_dir = tmp_path / "home"
    (home_dir / ".sagaai").mkdir(parents=True)
    (home_dir / ".sagaai" / "encryption_key").write_text("k" * 44, encoding="utf-8")
    monkeypatch.setenv("HOME", str(home_dir))
    return home_dir


def test_the_key_folder_outside_the_data_dir_is_denied(install, home, tmp_path):
    """The encryption key lives in ~/.sagaai, not next to the database."""
    workspace = tmp_path / "project"
    workspace.mkdir()

    blocked = seatbelt.sensitive_reads(str(workspace))

    assert str((home / ".sagaai").resolve()) in blocked


def test_a_workspace_that_is_the_install_keeps_its_credentials_closed(install, home):
    """Selecting the installation as the project must not open its stores.

    The code tree stays readable - that is the point of working on the
    platform - while the stores that hold credentials stay denied.
    """
    blocked = seatbelt.sensitive_reads(str(install.resolve()))

    for name in ("personal", "connectors", "keys"):
        assert str((install / name).resolve()) in blocked
    assert str((install / "sagaai.db").resolve()) in blocked
    assert str((install / "core").resolve()) not in blocked


def test_a_workspace_that_is_the_install_still_reads_its_code(install, home):
    """The denial is targeted: an ordinary source folder is not on the list."""
    blocked = seatbelt.sensitive_reads(str(install.resolve()))

    assert str((install / "core").resolve()) not in blocked
    assert str((install / "core" / "app.py").resolve()) not in blocked


def test_a_store_outside_the_workspace_is_denied(install, home, tmp_path):
    """The ordinary project keeps its credentials closed from the run."""
    workspace = tmp_path / "project"
    workspace.mkdir()

    blocked = seatbelt.sensitive_reads(str(workspace))

    assert str((install / "sagaai.db").resolve()) in blocked
    assert str((install / "personal").resolve()) in blocked


def test_a_missing_key_folder_is_not_reported(install, home, tmp_path):
    """A path that does not exist is left out: the rule names real files."""
    (home / ".sagaai" / "encryption_key").unlink()
    (home / ".sagaai").rmdir()
    workspace = tmp_path / "project"
    workspace.mkdir()

    blocked = seatbelt.sensitive_reads(str(workspace))

    assert str((home / ".sagaai").resolve()) not in blocked


# SPDX-FileCopyrightText: 2026 SagaAI Platform, Deinekin T.V.
# SPDX-License-Identifier: PolyForm-Noncommercial-1.0.0
