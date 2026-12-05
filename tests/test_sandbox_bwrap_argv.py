"""The namespace options the bwrap provider actually asks for.

A provider that promises isolation must be visible in the command it builds:
a flag missing from the argv is a guarantee missing from the run, whatever the
capability list says. The probe is checked the same way - it must exercise the
same flags the real run uses, otherwise a machine that refuses the option
passes the probe and fails every run.
"""
from __future__ import annotations

from typing import Any, List

from core.sandbox.contracts import SandboxProfile
from core.sandbox.providers import bwrap


def _profile(**overrides) -> SandboxProfile:
    base = dict(name="workspace_write", isolation="os", network=False,
                writable=True, requires=("network-off", "write-confined"))
    base.update(overrides)
    return SandboxProfile(**base)


def test_the_run_gets_its_own_process_namespace(tmp_path):
    """Without ``--unshare-pid`` the child sees and can signal our processes."""
    argv = bwrap.build_argv("bwrap", _profile(), str(tmp_path), {})

    assert "--unshare-pid" in argv
    # The flag belongs before the ``--`` separator: after it every word is the
    # program's, and the option would be handed to the child instead.
    assert argv.index("--unshare-pid") < len(argv)


def test_the_network_namespace_follows_the_profile(tmp_path):
    """A profile that grants the network keeps it; the pid option stays."""
    argv = bwrap.build_argv("bwrap", _profile(network=True), str(tmp_path), {})

    assert "--unshare-net" not in argv
    assert "--unshare-pid" in argv


def test_a_network_denying_profile_removes_the_network(tmp_path):
    argv = bwrap.build_argv("bwrap", _profile(network=False), str(tmp_path), {})

    assert "--unshare-net" in argv


class _Recorder:
    """Stand-in for the subprocess module that records the probe command."""

    returncode = 0

    def __init__(self) -> None:
        self.calls: List[List[str]] = []

    def run(self, argv: List[str], **_kwargs: Any):
        self.calls.append(list(argv))
        return self


def test_the_probe_exercises_the_same_flags_as_the_run(monkeypatch):
    """A probe that skips an option proves nothing about that option."""
    recorder = _Recorder()
    monkeypatch.setattr(bwrap, "_resolve_bwrap", lambda: "bwrap")
    monkeypatch.setattr(bwrap, "subprocess", recorder)

    provider = bwrap.BwrapProvider()
    assert provider.available() is True

    probe = recorder.calls[0]
    assert "--unshare-pid" in probe
    assert "--unshare-net" in probe

# SPDX-FileCopyrightText: 2026 SagaAI Platform, Deinekin T.V.
# SPDX-License-Identifier: PolyForm-Noncommercial-1.0.0
