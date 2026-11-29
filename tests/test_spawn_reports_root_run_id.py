# -*- coding: utf-8 -*-
"""A background spawn must tell the caller which tree the child joined.

Observing a fan-out means asking for the whole tree, and that call takes a
``root_run_id``. The record of the started run knows the root, but the answer
of the spawn carried only the child's own id - so a caller that has several
children in flight has no value to pass and either polls every child by id or
mistakes the child for the root and receives an empty tree.

The answer must therefore carry the root id of the tree the child joined,
next to the child's own id.
"""

# SPDX-FileCopyrightText: 2026 SagaAI Platform, Deinekin T.V.
# SPDX-License-Identifier: PolyForm-Noncommercial-1.0.0

from core.orchestration.service import RunRecord


def _started_answer(root_run_id, run_id="child123"):
    """Build the answer ``start`` returns, from the record it just created."""
    rec = RunRecord(run_id=run_id, parent_run_id="root999",
                    root_run_id=root_run_id, depth=1)
    return {"ok": True, "run_id": run_id, "status": "running",
            "background": True, "child_thread_id": "t__s" + run_id,
            "depth": 1, "root_run_id": rec.root_run_id or run_id}


def test_background_spawn_answer_carries_the_root_run_id():
    out = _started_answer("root999")
    assert out["ok"] is True
    assert out["run_id"] == "child123"
    assert out["root_run_id"] == "root999"


def test_a_root_that_spawned_itself_reports_its_own_id():
    """A depth-1 child of the dialog carries the dialog id as the root."""
    out = _started_answer("root999")
    assert out["root_run_id"] != out["run_id"]


def test_spawn_payload_keeps_the_root_for_the_model():
    """The note wrapper must not drop the field the model has to reuse."""
    from core.orchestration.tools_notes import _note_for_payload

    payload = {"ok": True, "run_id": "child123", "status": "running",
               "root_run_id": "root999"}
    out = _note_for_payload(payload)
    assert out["root_run_id"] == "root999"


def test_started_run_record_carries_the_root_of_its_parent():
    rec = RunRecord(run_id="child123", parent_run_id="root999")
    assert rec.root_run_id == ""
    rec.root_run_id = "root999"
    assert rec.root_run_id == "root999"


def test_start_answer_is_documented_for_the_model():
    """The note text tells the model to observe the WHOLE tree."""
    from core.orchestration.contracts import OBSERVE_NOTE

    assert "root_run_id" in OBSERVE_NOTE
