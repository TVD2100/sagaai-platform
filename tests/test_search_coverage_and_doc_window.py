# -*- coding: utf-8 -*-
"""Code search reports its coverage, and a large managed doc is readable.

A search that stops at the match cap looks identical to a complete one: the
caller sees ``truncated: true`` and "100 matches" and concludes the project
contains the pattern. ``files_total``/``coverage``/``partial_scan`` turn that
silent stop into a stated fact. ``read_doc`` gains the same line window
``read_file`` already has, because PROJECT_MAP.md outgrew the tool-result cap
and the middle of the document used to be lost without a trace.
"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))


# ─── Noise directories ─────────────────────────────────────────────────────


def test_task_state_journals_are_not_scanned():
    """Journals are the largest directory tree and contain no project code."""
    from dev_agent import workspace_tools as wt
    from dev_agent.tools import files as files_tools

    assert "task_states" in wt.SKIP_DIRS
    assert "task_states" in files_tools._SKIP_DIRS


def test_the_walk_skips_a_task_states_directory(tmp_path, monkeypatch):
    """The constant has to reach the walk, not just exist."""
    from dev_agent import config
    from dev_agent import workspace_tools as wt

    (tmp_path / "pkg").mkdir()
    (tmp_path / "pkg" / "mod.py").write_text("x = 1\n", encoding="utf-8")
    (tmp_path / "task_states" / "task_1").mkdir(parents=True)
    (tmp_path / "task_states" / "task_1" / "journal.md").write_text(
        "Active Task\n", encoding="utf-8")
    monkeypatch.setattr(config, "PROJECT_ROOT", tmp_path)

    found = [p.name for p in wt._iter_project_files(tmp_path)]

    assert "mod.py" in found
    assert "journal.md" not in found


# ─── Coverage reporting ───────────────────────────────────────────────────


def test_a_capped_search_states_how_much_it_covered(tmp_path, monkeypatch):
    """A cap reached in the first file must not read as a full result."""
    from dev_agent import config
    from dev_agent import workspace_tools as wt

    for i in range(5):
        (tmp_path / f"f{i}.py").write_text("needle\n" * 50, encoding="utf-8")
    monkeypatch.setattr(config, "PROJECT_ROOT", tmp_path)

    result = wt.search_in_files("needle", max_results=10)

    assert result["truncated"] is True
    assert result["files_total"] == 5
    assert result["files_scanned"] == 1
    assert result["coverage"] == 0.2
    assert result["partial_scan"] is True


def test_a_complete_search_reports_full_coverage(tmp_path, monkeypatch):
    """The flag is meaningful in both directions."""
    from dev_agent import config
    from dev_agent import workspace_tools as wt

    for i in range(3):
        (tmp_path / f"f{i}.py").write_text(f"value_{i}\n", encoding="utf-8")
    monkeypatch.setattr(config, "PROJECT_ROOT", tmp_path)

    result = wt.search_in_files("value_1")

    assert result["files_scanned"] == 3
    assert result["files_total"] == 3
    assert result["coverage"] == 1.0
    assert result["partial_scan"] is False


def test_an_empty_scope_reports_full_coverage_not_division_by_zero(tmp_path,
                                                                  monkeypatch):
    """No files scanned is a complete scan of nothing."""
    from dev_agent import config
    from dev_agent import workspace_tools as wt

    monkeypatch.setattr(config, "PROJECT_ROOT", tmp_path)

    result = wt.search_in_files("anything")

    assert result["files_total"] == 0
    assert result["coverage"] == 1.0
    assert result["partial_scan"] is False


def test_an_unreadable_file_still_counts_towards_coverage(tmp_path,
                                                          monkeypatch):
    """A skipped file was reached by the scan, so it is covered, not missing."""
    from dev_agent import config
    from dev_agent import workspace_tools as wt

    (tmp_path / "ok.py").write_text("needle\n", encoding="utf-8")
    big = tmp_path / "big.py"
    big.write_text("x" * 100, encoding="utf-8")
    monkeypatch.setattr(config, "PROJECT_ROOT", tmp_path)
    monkeypatch.setattr(config, "MAX_FILE_SIZE_BYTES", 50)

    result = wt.search_in_files("needle")

    assert result["files_total"] == 2
    assert result["files_scanned"] == 2
    assert result["files_skipped_large"] == 1
    assert result["match_count"] == 1


# ─── read_doc window ──────────────────────────────────────────────────────


def _write_doc(tmp_path, monkeypatch, lines):
    from dev_agent import config

    path = tmp_path / "PROJECT_MAP.md"
    path.write_text("\n".join(lines), encoding="utf-8")
    monkeypatch.setattr(config, "PROJECT_MAP_FILE", path)
    return path


def test_read_doc_without_a_window_returns_everything(tmp_path, monkeypatch):
    """The old call shape must keep working unchanged."""
    from dev_agent import workspace_tools as wt

    _write_doc(tmp_path, monkeypatch, ["one", "two", "three"])
    result = wt.read_doc("map")

    assert result["ok"] is True
    assert result["content"] == "one\ntwo\nthree"
    assert result["total_lines"] == 3


def test_read_doc_honours_offset_and_limit(tmp_path, monkeypatch):
    """A window carries absolute line numbers and reports what is left."""
    from dev_agent import workspace_tools as wt

    _write_doc(tmp_path, monkeypatch, [f"line{i}" for i in range(1, 11)])
    result = wt.read_doc("map", offset=4, limit=3)

    assert result["total_lines"] == 10
    assert result["offset"] == 4
    assert result["returned_lines"] == 3
    # Lines 1-10, the window is 4-6, so 7-10 remain.
    assert result["remaining"] == 4
    assert result["content"].splitlines() == ["4|line4", "5|line5", "6|line6"]


def test_read_doc_reads_the_tail_from_a_window(tmp_path, monkeypatch):
    """An offset near the end yields the tail, not an empty window."""
    from dev_agent import workspace_tools as wt

    _write_doc(tmp_path, monkeypatch, [f"line{i}" for i in range(1, 11)])
    result = wt.read_doc("map", offset=9)

    assert result["returned_lines"] == 2
    assert result["remaining"] == 0
    assert "9|line9" in result["content"]


def test_read_doc_rejects_a_bad_window(tmp_path, monkeypatch):
    """A negative offset is a caller mistake, not a silent full read."""
    from dev_agent import workspace_tools as wt

    _write_doc(tmp_path, monkeypatch, ["one", "two"])

    assert wt.read_doc("map", offset=0)["ok"] is False
    assert wt.read_doc("map", limit=-1)["ok"] is False


def test_read_doc_keeps_the_unknown_doc_error():
    """The window support must not swallow the type check."""
    from dev_agent import workspace_tools as wt

    result = wt.read_doc("nonsense")

    assert result["ok"] is False
    assert "Unknown doc" in result["error"]


def test_the_catalog_documents_the_read_doc_window():
    """A tool whose arguments are unknown cannot be called with them."""
    from dev_agent.tool_catalog_data import WORKSPACE_TOOL_ARGS

    spec = WORKSPACE_TOOL_ARGS["read_doc"]
    assert spec["required"] == {"doc"}
    assert "offset" in spec["optional"]
    assert "limit" in spec["optional"]
