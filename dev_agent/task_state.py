# -*- coding: utf-8 -*-
"""Task State - per-thread task journal (external memory) for DevAgent.

For EVERY task (big or small) DevAgent maintains one Markdown journal file
for the current dialog thread. The journal belongs to the DIALOG, not to the
project, so it lives in the dialog folder of the data dir:

    <history>/<thread_id>/task_states/TASK_STATE__<thread_id>.md

A task started in one workspace and continued in another is the same task;
the journal follows the dialog, and a journal left in the old project runtime
folder is migrated on first use.

Key behaviours (v3):

* The file name embeds the dialog thread id. The thread id and the file
  path are passed to the model inside the injected context block (meta
  info in the system prompt), so the agent always knows WHERE the journal
  lives (see task_state_for_context()).
* The file is NEVER deleted. When a task completes, its condensed summary
  is archived into the "Task History" section of the SAME file; when a new
  task starts in the SAME thread, it is appended to the SAME journal (one
  journal per thread, many tasks).
* Each plan step supports a ``- context:`` meta line - the condensed state
  the NEXT step needs - so the agent can continue correctly even when a
  large part of its chat history is truncated (economy mode).
* Each active task gets its OWN numbered working folder
  ``task_states/<thread_id>/task_NN/`` (NN increments per thread). The path
  is recorded in the ``- task_dir:`` meta line of the journal and injected
  into the LLM context, so the agent can keep per-task work files
  (problem.md, analysis.md, ...) there via the standard file tools.
* The optional Analysis / Requests sections hold the research notes and
  the agent↔user requests of the current task.

Journal layout::

    # Task State Journal
    ## Active Task
    - started: <iso>
    - updated: <iso>
    - task_dir: <...>/task_states/<thread_id>/task_NN
    ### Task
    ### Architecture
    ### Plan
    ### Step 1 - ... (status: done)
    ### Progress
    ### Handoff
    ### Analysis
    ### Requests
    ## Task History
    ### Completed 1 - <title>
    - finished: <iso>
    - completed_steps: 2/3
    - summary: <condensed context>

The Active Task block is injected into the LLM context before every request
by the agent loop (agent_loop._maybe_task_state_context).

A legacy project-root TASK_STATE.md (previous format) is migrated once into
the new journal by _migrate_legacy_file() - nothing is lost, the old file is
kept under a .legacy name.

Only plain stdlib is used. Writes use explicit UTF-8 encoding and are
preceded by a best-effort backup via BackupManager.
"""
from __future__ import annotations

import re
import threading
import time
from contextlib import contextmanager
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Dict, Iterator, List, Optional

from . import config
from .backup_manager import BackupManager

# Journal file naming: TASK_STATE__<thread_id>.md
TASK_STATE_PREFIX = "TASK_STATE__"
TASK_STATE_SUFFIX = ".md"
# Legacy file name (project root) kept for one-time migration.
TASK_STATE_FILENAME = "TASK_STATE.md"

# Hard cap on how many characters are injected into the LLM context.
MAX_STATE_CHARS = 8000

# Active-task section keys (canonical, lowercase keys used by the tools).
_SECTION_KEYS = {"task", "architecture", "plan", "progress", "handoff",
                 "analysis", "requests"}
_SECTION_TITLES = {
    "task": "Task",
    "architecture": "Architecture",
    "plan": "Plan",
    "progress": "Progress",
    "handoff": "Handoff",
    "analysis": "Analysis",
    "requests": "Requests",
}

# Canonical order of active-task sections inside the injected LLM context
# block (Task -> Progress -> Handoff -> Plan -> Analysis -> Requests).
_CONTEXT_ORDER = ("task", "progress", "handoff", "plan", "analysis", "requests")

# Per-section character budgets for the injected context block (compact view).
# The full journal always stays on disk; the injection shows only the freshest
# facts of every section, so a grown journal never pushes the newest state out.
_CONTEXT_BUDGETS = {
    "task": 600,
    "progress": 400,
    "handoff": 1500,
    "plan": 2500,
    "analysis": 1000,
    "requests": 500,
    "architecture": 800,
}

# Character budget reserved for the Recent Task History slice of the
# injection. Without a reserve the active sections (budgeted to 7300
# characters together) left the history 47-164 characters of an 8000
# character block, so the completed-task record was effectively invisible.
_HISTORY_CONTEXT_BUDGET = 1200

# Top-level journal sections.
_TOP_TITLES = {"active_task": "Active Task", "task_history": "Task History"}

_NOT_SET_MARKER = "_(not set)_"


class TaskStateError(Exception):
    """Raised when task-state operations receive invalid input."""


# ─── Thread id & paths ─────────────────────────────────────────────────────────

#: Per-Python-thread journal scope. A child run executes on its own Python
#: thread while ``config.ACTIVE_THREAD_ID`` still points at the dialog the
#: process is serving; the scope pins the child's id without touching the
#: global, so parallel children cannot overwrite each other's journal path.
_SCOPE = threading.local()


def current_thread_id(thread_id: Optional[str] = None) -> str:
    """Return a journal thread id, normalised to the file-name form.

    Resolution order: the explicit *thread_id*, then the id pinned by
    :func:`thread_scope` for this Python thread, then the live
    ``config.ACTIVE_THREAD_ID``. The first two are what make a child run safe:
    a child executes on its own Python thread while the global still points at
    whichever dialog the process is serving, so a global-only lookup would
    write the child's journal into the parent's file. Falls back to
    ``nothread`` when no source has a value (single-file mode / no dialog
    attached), so a journal is always written.
    """
    tid = (thread_id or "").strip() or (getattr(_SCOPE, "thread_id", "") or "").strip()
    if not tid:
        tid = (getattr(config, "ACTIVE_THREAD_ID", "") or "").strip()
    if not tid:
        return "nothread"
    safe = re.sub(r"[^A-Za-z0-9_-]+", "_", tid).strip("_")
    return safe or "nothread"


@contextmanager
def thread_scope(thread_id: str) -> Iterator[None]:
    """Pin *thread_id* as the journal thread for the current Python thread.

    Used by a child run: every journal call inside the block resolves to the
    child's file even though the process-wide active thread id belongs to a
    dialog. Restores the previous value on exit, so nesting is safe and a
    thread never keeps a stale id after its run finished.
    """
    previous = getattr(_SCOPE, "thread_id", "")
    _SCOPE.thread_id = (thread_id or "").strip()
    try:
        yield
    finally:
        _SCOPE.thread_id = previous


def _journal_base_override() -> Optional[Path]:
    """Return the journal folder a caller chose explicitly, or None.

    A caller that replaces ``config.TASK_STATES_DIR`` (a test isolating one
    run, a maintenance script) means exactly that folder, so it wins over the
    default location. The comparison against the recorded default is what
    separates such a choice from the value a workspace switch computed on
    its own.
    """
    base = Path(config.TASK_STATES_DIR)
    default = getattr(config, "TASK_STATES_DIR_DEFAULT", None)
    if default is None:
        return base
    try:
        if Path(default) == base:
            return None
    except TypeError:
        pass
    return base


def _history_states_dir(thread_id: Optional[str] = None) -> Optional[Path]:
    """Default journal directory of a dialog: ``history/<tid>/task_states``.

    The journal belongs to the DIALOG, not to the folder the dialog happens to
    develop: a task started in one workspace and continued in another is the
    same task, and a journal stored inside the project vanished the moment the
    workspace changed. Keeping it next to the dialog's own files makes such a
    switch harmless and lets a reader address one dialog's journal without
    knowing any workspace at all.

    Returns None when no dialog thread is attached, so a caller can fall back
    to the runtime folder (single-file mode, maintenance scripts).
    """
    tid = current_thread_id(thread_id)
    if not tid or tid == "nothread":
        return None
    try:
        from core.paths import get_thread_dir
        return Path(get_thread_dir(tid)) / "task_states"
    except Exception:
        return None


def journal_candidates(thread_id: Optional[str] = None) -> List[Path]:
    """Folders a thread's journal may live in, the write location first.

    The first entry is where a journal is WRITTEN; the rest are places an
    older install kept it, so a journal written before the storage move is
    still found. An explicit ``config.TASK_STATES_DIR`` override collapses the
    list to that single folder: a caller that redirected the journal storage
    does not want a stale file of another location read behind its back.
    """
    tid = current_thread_id(thread_id)
    override = _journal_base_override()
    if override is not None:
        return [override]
    dirs: List[Path] = []
    history = _history_states_dir(tid)
    if history is not None:
        dirs.append(history)
    runtime = Path(config.TASK_STATES_DIR)
    if runtime not in dirs:
        dirs.append(runtime)
    return dirs


def _journal_name(thread_id: str) -> str:
    """File name of one thread's journal."""
    return f"{TASK_STATE_PREFIX}{thread_id}{TASK_STATE_SUFFIX}"


def _migrate_journal_to_home(thread_id: Optional[str] = None) -> Optional[Path]:
    """Move a journal from an older location into the write folder.

    Called before a write: the journal of a thread served before the storage
    move still sits in the project runtime folder, and writing a fresh file
    next to it would leave the readable content behind. The move is a rename,
    falling back to a copy when the two folders are on different devices; the
    per-task folders travel with the journal. A failed move is not fatal - the
    caller then keeps using the old location.
    """
    tid = current_thread_id(thread_id)
    dirs = journal_candidates(tid)
    if len(dirs) < 2:
        return None
    name = _journal_name(tid)
    home = dirs[0] / name
    if home.exists():
        return None
    for legacy_dir in dirs[1:]:
        source = legacy_dir / name
        if not source.is_file():
            continue
        try:
            dirs[0].mkdir(parents=True, exist_ok=True)
            try:
                source.rename(home)
            except OSError:
                home.write_text(source.read_text(encoding=config.DEFAULT_ENCODING),
                                encoding=config.DEFAULT_ENCODING)
                source.unlink()
        except OSError:
            return None
        legacy_tasks = legacy_dir / tid
        target_tasks = dirs[0] / tid
        if legacy_tasks.is_dir() and not target_tasks.exists():
            try:
                legacy_tasks.rename(target_tasks)
            except OSError:
                pass
        return home
    return None


def _ensure_state_dir(thread_id: Optional[str] = None) -> Path:
    """Create (if needed) and return the directory holding this journal.

    The thread id is resolved once here and passed down explicitly, so the
    folder this call creates and the file a later write targets cannot
    disagree about which thread they serve. A journal left in an older
    location by a previous install is moved here first, so the write below
    extends it instead of starting a second, empty file.
    """
    tid = current_thread_id(thread_id)
    base = journal_candidates(tid)[0]
    base.mkdir(parents=True, exist_ok=True)
    _migrate_journal_to_home(tid)
    return base


def task_state_path(thread_id: Optional[str] = None) -> Path:
    """Absolute path of a thread's journal file (explicit id wins).

    The id is resolved ONCE, before the base directory is chosen. Resolving
    it a second time for the file name would let a concurrent step publish
    another id in between and hand back a path that belongs to neither
    thread.

    The path points at an existing file when one of the candidate folders
    still holds it (a journal written before the storage move), and at the
    write folder otherwise, so a caller that writes to the result always
    writes where the journal belongs.
    """
    tid = current_thread_id(thread_id)
    dirs = journal_candidates(tid)
    name = _journal_name(tid)
    for folder in dirs:
        candidate = folder / name
        if candidate.is_file():
            return candidate
    return dirs[0] / name


def thread_states_dir(thread_id: Optional[str] = None) -> Path:
    """Absolute path of a thread's per-task folders directory.

    The id is resolved before the base is chosen, so a folder created from
    this path always ends up under the same thread the caller asked about.

    The dialog-owned folder (``history/<tid>/task_states``) is already unique
    to the thread, so the task folders sit directly inside it. The shared
    runtime folder hosts the journals of every thread, so there the thread id
    is the separating level.
    """
    tid = current_thread_id(thread_id)
    base = journal_candidates(tid)[0]
    history = _history_states_dir(tid)
    if history is not None and base == history:
        return base
    return base / tid


def _clear_current_marker(base: Path) -> None:
    """Rename any ``task_NN (current)`` folder back to plain ``task_NN``.

    When a plain ``task_NN`` folder already exists next to the marker (for
    example a copy created out of band), the marker folder's content is
    merged into it instead of a failing rename; an emptied marker folder
    is removed. Name collisions inside the merge get a numeric suffix.
    """
    if not base.exists():
        return
    for child in base.iterdir():
        if not child.is_dir():
            continue
        m = re.match(r"^task_(\d+) \(current\)$", child.name)
        if not m:
            continue
        plain = base / f"task_{m.group(1)}"
        if not plain.exists():
            child.rename(plain)
            continue
        for item in list(child.iterdir()):
            target = plain / item.name
            if target.exists():
                n = 2
                while (plain / f"{item.name} ({n})").exists():
                    n += 1
                target = plain / f"{item.name} ({n})"
            item.rename(target)
        try:
            child.rmdir()
        except OSError:
            pass


def _task_folder_number(name: str) -> Optional[int]:
    """Return the NN of a task folder name (with or without `(current)`)."""
    m = re.match(r"^task_(\d+)(?:\s*\(current\))?$", name)
    if not m:
        return None
    return int(m.group(1))


def _plain_task_dir_path(path: Path) -> Path:
    """Return the PLAIN (marker-free) form of a task folder path.

    The journal always stores the plain path (stable for the whole task
    life); the ``(current)`` marker exists only on disk and moves when a
    new task starts.
    """
    n = _task_folder_number(path.name)
    if n is None:
        return path
    return path.parent / f"task_{n}"


def _allocate_next_task_dir(thread_id: Optional[str] = None) -> Path:
    """Create and return the next numbered CURRENT-task folder for this thread.

    Scans ``task_states/<thread_id>/`` for existing ``task_NN`` folders and
    creates ``task_<max+1>`` (renamed to ``task_<max+1> (current)``). The
    ``(current)`` marker is moved off the previous folder. Numbering only
    grows within one thread - and *thread_id* selects WHICH thread, so a
    child run's folders never mix with its parent's.
    """
    base = thread_states_dir(thread_id)
    base.mkdir(parents=True, exist_ok=True)
    _clear_current_marker(base)
    max_n = 0
    for child in base.iterdir():
        if child.is_dir():
            n = _task_folder_number(child.name)
            if n is not None:
                max_n = max(max_n, n)
    plain = base / f"task_{max_n + 1}"
    plain.mkdir(parents=True, exist_ok=True)
    marked = base / f"task_{max_n + 1} (current)"
    plain.rename(marked)
    return marked


def current_task_dir(thread_id: Optional[str] = None) -> Optional[Path]:
    """Return the on-disk folder of the CURRENT Active Task, or None.

    The journal stores the plain path (no marker), e.g. ``.../task_1``; the
    actual folder on disk is ``task_1`` or ``task_1 (current)``. Both names
    resolve to the same folder here. Returns None when the journal has no
    task_dir meta or the folder does not exist.
    """
    path = task_state_path(thread_id)
    if not path.exists():
        return None
    try:
        content = path.read_text(encoding=config.DEFAULT_ENCODING)
    except OSError:
        return None
    top = _split_top_sections(content)
    raw = (_read_active_meta(top.get("active_task", "")).get("task_dir") or "").strip()
    if not raw:
        return None
    p = Path(raw)
    if not p.is_absolute():
        p = config.PROJECT_ROOT / p
    if p.exists():
        return p
    marked = p.parent / (p.name + " (current)")
    return marked if marked.exists() else None


def _now_iso() -> str:
    """Current UTC time as a human-friendly ISO string."""
    return datetime.now(timezone.utc).isoformat(timespec="seconds")


def _backup_if_exists(path: Path) -> None:
    """Best-effort backup of *path* before it is overwritten.

    Failures are swallowed so a backup issue never blocks the write.
    """
    if not path.exists():
        return
    try:
        bm = BackupManager()
        bm.create_backup(str(path), note="pre-task-state-overwrite backup")
    except Exception:
        pass


# ─── Parsing helpers ───────────────────────────────────────────────────────────

def _split_top_sections(content: str) -> Dict[str, str]:
    """Split a journal into '## Active Task' / '## Task History' sections."""
    result: Dict[str, str] = {}
    lines = content.split("\n")
    current: Optional[str] = None
    buf: List[str] = []
    for ln in lines:
        m = re.match(r"^##\s+([A-Za-zА-Яа-яЁё_ -]+)\s*$", ln.strip())
        if m:
            if current:
                result[current] = "\n".join(buf).strip()
            title = m.group(1).strip().lower().replace(" ", "_")
            current = title if title in _TOP_TITLES else None
            buf = []
        else:
            if current:
                buf.append(ln)
    if current:
        result[current] = "\n".join(buf).strip()
    return result


def _split_active_sections(active_body: str) -> Dict[str, str]:
    """Split the Active Task body into '### Task/Architecture/Plan/...' blocks.

    Step headings (``### Step <digit> ...``) never match the heading regex
    (digits are not allowed by the character class), so they stay inside the
    Plan block.
    """
    result: Dict[str, str] = {}
    lines = (active_body or "").split("\n")
    current: Optional[str] = None
    buf: List[str] = []
    for ln in lines:
        m = re.match(r"^###\s+([A-Za-zА-Яа-яЁё_ -]+)\s*$", ln.strip())
        if m:
            if current:
                result[current] = "\n".join(buf).strip()
            title = m.group(1).strip().lower().replace(" ", "_")
            current = title if title in _SECTION_KEYS else None
            buf = []
        else:
            if current:
                buf.append(ln)
    if current:
        result[current] = "\n".join(buf).strip()
    return result


def _parse_legacy(content: str) -> Dict[str, str]:
    """Parse the OLD project-root TASK_STATE.md format (## Task / ## Plan ...)."""
    result: Dict[str, str] = {}
    current: Optional[str] = None
    buf: List[str] = []
    for ln in content.split("\n"):
        m = re.match(r"^##\s+([A-Za-zА-Яа-яЁё_ -]+)\s*$", ln.strip())
        if m:
            title = m.group(1).strip().lower().replace(" ", "_")
            if title in _SECTION_KEYS:
                if current:
                    result[current] = "\n".join(buf).strip()
                current = title
                buf = []
                continue
        if current:
            buf.append(ln)
    if current:
        result[current] = "\n".join(buf).strip()
    return result


def _read_active_meta(active_body: str) -> Dict[str, str]:
    """Read meta lines (started/updated/status) at the top of the Active Task."""
    meta: Dict[str, str] = {}
    for ln in (active_body or "").splitlines():
        if ln.strip().startswith("###"):
            break
        m = re.match(r"^- (started|updated|status|task_dir):\s*(.*)$", ln.strip())
        if m:
            meta[m.group(1)] = m.group(2).strip()
    return meta


def _parse_history_entries(content: str) -> List[Dict[str, str]]:
    """Parse the Task History section into a list of completed-task dicts.

    ``plan`` and ``summary`` are multi-line: their continuation lines are
    indented and keep the newlines, so the archived plan of a finished task
    survives a read-render round trip without being flattened into one line.
    """
    if not content:
        return []
    entries: List[Dict[str, str]] = []
    blocks = re.split(r"(?m)^###\s+Completed\s+\d+\s*[-:]+\s*", content)
    for block in blocks[1:]:
        lines = block.split("\n")
        if not lines:
            continue
        entry: Dict[str, str] = {"task": lines[0].strip(), "summary": ""}
        collected: Dict[str, List[str]] = {"plan": [], "summary": []}
        open_field = ""
        for ln in lines[1:]:
            s = ln.strip()
            m = re.match(
                r"^- (started|finished|status|completed_steps|task_dir|plan|summary):\s*(.*)$",
                s,
            )
            if m:
                key = m.group(1)
                if key in collected:
                    open_field = key
                    if m.group(2).strip():
                        collected[key].append(m.group(2).strip())
                else:
                    open_field = ""
                    entry[key] = m.group(2).strip()
            elif open_field and s:
                collected[open_field].append(s)
        for key, parts in collected.items():
            entry[key] = "\n".join(parts).strip()
        entries.append(entry)
    return entries


def _parse_step(line: str) -> Optional[Dict[str, Any]]:
    """Parse a plan step heading into a dict.

    Input: `### Step 3 - Some title` (em-dash, hyphen or colon accepted).
    Output: {"num": 3, "title": "Some title", "id": "step_3"}.
    """
    m = re.match(
        r"^###\s+Step\s+(\d+)\s*(?:\s*[\u2014\u2013\-:]\s*|\s+)(.+?)\s*$",
        line.strip(),
        re.IGNORECASE,
    )
    if not m:
        return None
    num = int(m.group(1))
    title = re.sub(r"\s*\(status:[^)]*\)", "", m.group(2)).strip()
    return {"num": num, "title": title, "id": f"step_{num}"}


def extract_step_ids(content: str) -> List[str]:
    """Return the list of plan step ids present in a plan text."""
    ids: List[str] = []
    for ln in content.split("\n"):
        if ln.strip().startswith("### Step "):
            info = _parse_step(ln)
            if info:
                ids.append(info["id"])
    return ids


# ─── Rendering ─────────────────────────────────────────────────────────────────

def render_active_task(
    task: str = "",
    architecture: str = "",
    plan: str = "",
    progress: str = "",
    handoff: str = "",
    analysis: str = "",
    requests: str = "",
    started: str = "",
    task_dir: str = "",
) -> str:
    """Render the '## Active Task' journal section."""
    parts: List[str] = ["## Active Task", ""]
    parts.append(f"- started: {started or _now_iso()}")
    parts.append(f"- updated: {_now_iso()}")
    if task_dir:
        parts.append(f"- task_dir: {task_dir}")
    parts.append("")
    for key in ("task", "architecture", "plan", "progress", "handoff",
                "analysis", "requests"):
        value = (locals()[key] or "").strip()
        parts.append(f"### {_SECTION_TITLES[key]}")
        parts.append("")
        parts.append(value if value else _NOT_SET_MARKER)
        parts.append("")
    return "\n".join(parts).rstrip()


def render_task_history(entries: List[Dict[str, str]]) -> str:
    """Render the '## Task History' journal section from completed-task dicts.

    The plan of a finished task is rendered with its own continuation lines,
    so the archived record shows what was planned, not just how many steps
    were done.
    """
    if not entries:
        return f"## Task History\n\n{_NOT_SET_MARKER}"
    parts: List[str] = ["## Task History", ""]
    for i, entry in enumerate(entries, start=1):
        raw_title = (entry.get("task") or "Completed task").strip()
        title = (raw_title.splitlines() or ["Completed task"])[0][:120]
        parts.append(f"### Completed {i} - {title}")
        for key in ("started", "finished", "status", "completed_steps", "task_dir"):
            value = (entry.get(key) or "").strip()
            if value:
                parts.append(f"- {key}: {value}")
        plan = (entry.get("plan") or "").strip()
        if plan:
            parts.append("")
            plan_lines = plan.splitlines()
            parts.append(f"- plan: {plan_lines[0]}")
            for extra in plan_lines[1:]:
                parts.append("  " + extra)
        summary = (entry.get("summary") or "").strip()
        if summary:
            parts.append("")
            summary_lines = summary.splitlines()
            parts.append(f"- summary: {summary_lines[0]}")
            for extra in summary_lines[1:]:
                parts.append("  " + extra)
        parts.append("")
    return "\n".join(parts).rstrip()


def build_task_state(
    task: str = "",
    architecture: str = "",
    plan: str = "",
    progress: str = "",
    handoff: str = "",
    analysis: str = "",
    requests: str = "",
    history: Optional[List[Dict[str, str]]] = None,
    started: str = "",
    task_dir: str = "",
    thread_id: Optional[str] = None,
) -> str:
    """Render the complete journal file content.

    Missing active-task sections are scaffolded with ``_(not set)_`` so the
    file always has a stable, parseable structure.

    *thread_id* names the thread in the file header. It exists because a run
    registry writes into a CHILD journal while the process-wide active thread
    still belongs to the parent dialog: a header taken from the live thread
    would then contradict the file it sits in.
    """
    parts = [
        "# Task State Journal",
        "",
        f"> Thread: {current_thread_id(thread_id)}",
        "> Журнал задач этого диалога. Ведётся DevAgent автоматически.",
        "> Файл не удаляется: выполненные задачи архивируются в Task History,",
        "> а новые задачи этого же треда дополняют этот же файл.",
        "",
        render_active_task(
            task=task, architecture=architecture, plan=plan,
            progress=progress, handoff=handoff, analysis=analysis,
            requests=requests, started=started, task_dir=task_dir,
        ),
        "",
        render_task_history(history or []),
        "",
    ]
    return "\n".join(parts).rstrip() + "\n"


def _has_active_content(active: Dict[str, str]) -> bool:
    """True when the Active Task block carries any real content."""
    return any(
        (active.get(k) or "").strip() not in ("", _NOT_SET_MARKER)
        for k in _SECTION_KEYS
    )


def _summarize_active(active: Dict[str, str]) -> str:
    """Condensed context of a task: step facts + handoff facts.

    This is what the next stage (or the next task in the same thread) needs,
    so the agent keeps working correctly even when chat history is truncated.
    A step's verification line belongs here as much as its result: it records
    HOW the step was proven, which is exactly what a later reader cannot
    reconstruct from the code.
    """
    parts: List[str] = []
    plan_text = active.get("plan", "") or ""
    for ln in plan_text.splitlines():
        s = ln.strip()
        if s.startswith(("- context:", "- result:", "- verification:")):
            parts.append(s)
    handoff = (active.get("handoff") or "").strip()
    if handoff and handoff != _NOT_SET_MARKER:
        parts.append(handoff)
    return "\n".join(parts).strip()


def _archive_active_task(
    active: Dict[str, str],
    meta: Dict[str, str],
    finished: str,
    status: str = "done",
) -> Dict[str, str]:
    """Build a Task History entry from the current Active Task block.

    The entry keeps the PLAN itself, not only a count of its steps: an archive
    that says ``2/3`` without naming the third step tells a later reader
    nothing about what was left undone. The per-task working folder is kept
    for the same reason - the notes written during the task stay reachable
    from the archive that refers to them.
    """
    plan_text = active.get("plan", "") or ""
    steps = extract_step_ids(plan_text)
    done_count = len(re.findall(r"\(status:\s*done\)", plan_text))
    return {
        "task": (active.get("task") or "").strip() or "Unnamed task",
        "started": (meta.get("started") or "").strip(),
        "finished": finished,
        "status": status,
        "completed_steps": f"{done_count}/{len(steps)}" if steps else "",
        "task_dir": (meta.get("task_dir") or "").strip(),
        "summary": _summarize_active(active),
        "plan": plan_text.strip(),
    }


def _write_raw(text: str, thread_id: Optional[str] = None) -> Path:
    """Backup + write *text* to the journal file. Returns the path.

    ``_ensure_state_dir`` releases the GIL while it creates the folder, so a
    second resolution of the thread id after it could point at another
    project. The id is therefore pinned ONCE and reused for both steps.
    """
    tid = current_thread_id(thread_id)
    _ensure_state_dir(tid)
    path = task_state_path(tid)
    _backup_if_exists(path)
    path.write_text(text, encoding=config.DEFAULT_ENCODING)
    return path


def _write_journal(
    active: Dict[str, str],
    history: List[Dict[str, str]],
    started: str = "",
    task_dir: str = "",
    thread_id: Optional[str] = None,
) -> str:
    """Render + write the journal; returns the rendered text.

    ``task_dir`` is recorded into the ``- task_dir:`` meta line verbatim;
    an empty value means this write carries no per-task folder (no new
    folder is ever allocated here - allocation happens only when a task
    starts, see archive_and_start_task()).

    *thread_id* selects the journal file explicitly; without it the live
    dialog thread is used, which is right for every UI-driven call.
    """
    text = build_task_state(
        task=active.get("task", ""),
        architecture=active.get("architecture", ""),
        plan=active.get("plan", ""),
        progress=active.get("progress", ""),
        handoff=active.get("handoff", ""),
        analysis=active.get("analysis", ""),
        requests=active.get("requests", ""),
        history=history,
        started=started,
        task_dir=(task_dir or "").strip(),
        thread_id=thread_id,
    )
    _write_raw(text, thread_id)
    return text


def _migrate_legacy_file(thread_id: Optional[str] = None) -> bool:
    """One-time migration of a legacy project-root TASK_STATE.md.

    The old file is archived as the first Completed task in the new journal
    and renamed to TASK_STATE.md.legacy (data is never lost). Returns True
    when a migration actually happened.
    """
    legacy = config.PROJECT_ROOT / TASK_STATE_FILENAME
    target = task_state_path(thread_id)
    if not legacy.exists() or target.exists():
        return False
    try:
        content = legacy.read_text(encoding=config.DEFAULT_ENCODING)
        sections = _parse_legacy(content)
        if not any((sections.get(k) or "").strip() for k in _SECTION_KEYS):
            return False
        entry: Dict[str, str] = {
            "task": (sections.get("task") or "Legacy task").strip()[:200] or "Legacy task",
            "started": _now_iso(),
            "finished": _now_iso(),
            "status": "done",
            "completed_steps": "",
            "summary": _summarize_active(sections),
        }
        _write_raw(build_task_state(history=[entry], started=""), thread_id)
        legacy.rename(legacy.with_suffix(".md.legacy"))
        return True
    except Exception:
        return False


# ─── File operations (journal API) ─────────────────────────────────────────────

def ensure_task_state_file(force: bool = False) -> Dict[str, Any]:
    """Create a scaffolded journal when missing (or when *force*).

    Never overwrites an existing non-forced journal. Also performs the
    one-time migration of a legacy root TASK_STATE.md. Returns the
    tool-style result dict.
    """
    tid = current_thread_id()
    _ensure_state_dir(tid)
    migrated = _migrate_legacy_file(tid)
    path = task_state_path(tid)
    if path.exists() and not force:
        try:
            size = path.stat().st_size
        except OSError:
            size = 0
        return {
            "ok": True, "path": str(path), "thread_id": tid,
            "exists": True, "wrote": False, "migrated_legacy": migrated,
            "size_bytes": size,
        }
    if force:
        _backup_if_exists(path)
    try:
        text = build_task_state(history=[], started=_now_iso(), thread_id=tid)
        path.write_text(text, encoding=config.DEFAULT_ENCODING)
    except OSError as e:
        return {"ok": False, "error": str(e)}
    try:
        size = path.stat().st_size
    except OSError:
        size = 0
    return {
        "ok": True, "path": str(path), "thread_id": tid,
        "exists": True, "wrote": True, "migrated_legacy": migrated, "size_bytes": size,
    }


def read_task_state_at(path: str) -> Dict[str, Any]:
    """Read and parse ONE journal file by its absolute path.

    The regular :func:`read_task_state` resolves the file from the process-wide
    active thread id, which is right for a dialog and wrong for anything that
    works on ANOTHER thread's journal - a resume of a finished child, for
    example. That caller knows the exact file and must not be able to end up
    reading its own journal by accident, so the path is the only input here.

    Returns the same shape as :func:`read_task_state`; a missing or unreadable
    file answers ``exists: False`` (or ``ok: False``) instead of raising, as a
    journal is an aid and never a hard dependency.
    """
    target = Path(str(path or "").strip())
    if not str(path or "").strip() or not target.is_file():
        return {"ok": True, "path": str(target), "thread_id": "",
                "exists": False, "content": "", "sections": {},
                "step_ids": [], "task_dir": "", "history": [], "size_bytes": 0}
    try:
        content = target.read_text(encoding=config.DEFAULT_ENCODING)
    except OSError as e:
        return {"ok": False, "error": str(e), "path": str(target)}
    top = _split_top_sections(content)
    active = _split_active_sections(top.get("active_task", ""))
    meta = _read_active_meta(top.get("active_task", ""))
    entries = _parse_history_entries(top.get("task_history", ""))
    return {
        "ok": True,
        "path": str(target),
        "thread_id": "",
        "exists": True,
        "content": content,
        "sections": active,
        "task_dir": (meta.get("task_dir") or "").strip(),
        "step_ids": extract_step_ids(active.get("plan", "")),
        "history": entries,
        "size_bytes": len(content.encode(config.DEFAULT_ENCODING)),
    }


def read_task_state(compact: bool = False) -> Dict[str, Any]:
    """Read and parse this thread's journal.

    Returns {"ok", "path", "exists", "thread_id", "content", "sections"
    (active task task/architecture/plan/progress/handoff/analysis/requests),
    "task_dir" (the per-task working folder), "step_ids", "history"
    (completed tasks), "size_bytes"}. When the file is missing,
    returns exists=False (the feature must never be an error).

    With *compact* True a small working-state digest is returned instead of
    the full content/sections ("digest" key): the goal, the progress
    counter, the handoff facts, the freshest plan facts and the last
    completed task - the cheap way back into a task whose chat history was
    truncated.
    """
    tid = current_thread_id()
    _migrate_legacy_file(tid)
    path = task_state_path(tid)
    if not path.exists():
        return {
            "ok": True, "path": str(path), "thread_id": tid,
            "exists": False, "content": "", "sections": {}, "step_ids": [],
            "task_dir": "", "history": [], "size_bytes": 0,
            "compact": bool(compact), "digest": "",
        }
    try:
        content = path.read_text(encoding=config.DEFAULT_ENCODING)
    except OSError as e:
        return {"ok": False, "error": str(e)}
    top = _split_top_sections(content)
    active = _split_active_sections(top.get("active_task", ""))
    meta = _read_active_meta(top.get("active_task", ""))
    entries = _parse_history_entries(top.get("task_history", ""))
    size_bytes = len(content.encode(config.DEFAULT_ENCODING))
    if compact:
        return {
            "ok": True,
            "path": str(path),
            "thread_id": tid,
            "exists": True,
            "compact": True,
            "content": "",
            "digest": _compact_digest(path, meta, active, entries, tid),
            "sections": {},
            "task_dir": (meta.get("task_dir") or "").strip(),
            "step_ids": extract_step_ids(active.get("plan", "")),
            "history": entries,
            "size_bytes": size_bytes,
        }
    return {
        "ok": True,
        "path": str(path),
        "thread_id": tid,
        "exists": True,
        "compact": False,
        "content": content,
        "digest": "",
        "sections": active,
        "task_dir": (meta.get("task_dir") or "").strip(),
        "step_ids": extract_step_ids(active.get("plan", "")),
        "history": entries,
        "size_bytes": size_bytes,
    }


def archive_and_start_task(task: str, architecture: str = "", plan: str = "",
                           thread_id: Optional[str] = None) -> Dict[str, Any]:
    """Start a NEW task in this thread's journal.

    If the journal already has an Active Task with real content, it is first
    archived into Task History (requirement: a new task in the same thread
    extends the same file). The journal file itself is never deleted. A new
    numbered per-task folder ``task_states/<thread_id>/task_NN/`` is
    allocated and its path is recorded in the ``- task_dir:`` meta line.

    *thread_id* names the journal explicitly; without it the live dialog
    thread is used. An explicit id lets a parent open the journal of a
    delegated run before that run has started.
    """
    task = (task or "").strip()
    architecture = (architecture or "").strip()
    plan = (plan or "").strip()
    tid = current_thread_id(thread_id)
    _migrate_legacy_file(tid)
    path = task_state_path(tid)
    archived_previous = False
    history: List[Dict[str, str]] = []
    if path.exists():
        try:
            content = path.read_text(encoding=config.DEFAULT_ENCODING)
            top = _split_top_sections(content)
            active = _split_active_sections(top.get("active_task", ""))
            history = _parse_history_entries(top.get("task_history", ""))
            if _has_active_content(active):
                meta = _read_active_meta(top.get("active_task", ""))
                history.append(_archive_active_task(active, meta, _now_iso()))
                archived_previous = True
        except OSError as e:
            return {"ok": False, "error": str(e)}
    task_dir = _plain_task_dir_path(_allocate_next_task_dir(tid))
    text = build_task_state(
        task=task, architecture=architecture, plan=plan,
        history=history, started=_now_iso(), task_dir=str(task_dir),
        thread_id=tid,
    )
    try:
        _write_raw(text, tid)
    except OSError as e:
        return {"ok": False, "error": str(e)}
    return {
        "ok": True,
        "path": str(path),
        "thread_id": tid,
        "task_dir": str(task_dir),
        "size_bytes": len(text.encode(config.DEFAULT_ENCODING)),
        "step_ids": extract_step_ids(plan),
        "archived_previous": archived_previous,
        "history_entries": len(history),
    }


def update_task_state_section(section: str, content: str) -> Dict[str, Any]:
    """Update one section of the Active Task, preserving all others.

    Args:
        section: one of task|architecture|plan|progress|handoff|analysis|requests.
        content: new section body (without the `### Title` heading).

    Creates a scaffolded journal first if it does not exist.
    """
    key = (section or "").strip().lower()
    if key not in _SECTION_KEYS:
        return {"ok": False, "error": f"Unknown section: {section}. "
                                      f"Use one of: {', '.join(sorted(_SECTION_KEYS))}."}
    tid = current_thread_id()
    _migrate_legacy_file(tid)
    path = task_state_path(tid)
    if not path.exists():
        ensure_res = ensure_task_state_file()
        if not ensure_res.get("ok"):
            return ensure_res
    try:
        current = path.read_text(encoding=config.DEFAULT_ENCODING)
    except OSError as e:
        return {"ok": False, "error": str(e)}
    top = _split_top_sections(current)
    active = _split_active_sections(top.get("active_task", ""))
    history = _parse_history_entries(top.get("task_history", ""))
    meta = _read_active_meta(top.get("active_task", ""))
    active[key] = (content or "").strip()
    task_dir = meta.get("task_dir", "")
    if not task_dir:
        # A section write creates real active-task content: allocate the
        # per-task folder once and keep it from now on (stored as the
        # PLAIN path; the `(current)` marker exists only on disk).
        task_dir = str(_plain_task_dir_path(_allocate_next_task_dir(tid)))
    try:
        new_text = _write_journal(active, history, started=meta.get("started", ""),
                                  task_dir=task_dir, thread_id=tid)
    except OSError as e:
        return {"ok": False, "error": str(e)}
    return {"ok": True, "path": str(path), "section": key,
            "thread_id": tid,
            "size_bytes": len(new_text.encode(config.DEFAULT_ENCODING)),
            "step_ids": extract_step_ids(active.get("plan", ""))}


def _set_meta_line(block: List[str], key: str, value: str) -> List[str]:
    """Replace (or append) a `- key: value` meta line inside a step block.

    A multi-line value keeps its line structure: continuation lines are
    indented by two spaces, the same convention the archive uses for a
    multi-line plan or summary. Flattening a result into one line loses the
    very structure (items, steps, bullets) that makes it readable later.
    """
    prefix = f"- {key}:"
    rendered = [f"- {key}: {value.splitlines()[0] if value else ''}"]
    for extra in (value.splitlines()[1:] if value else []):
        rendered.append("  " + extra)
    found = False
    out: List[str] = []
    for ln in block:
        if ln.strip().startswith(prefix):
            out.extend(rendered)
            found = True
        else:
            out.append(ln)
    if not found:
        out.extend(rendered)
    return out


def update_plan_step_status(
    step_id: str,
    status: str = "done",
    verification: Optional[str] = None,
    result: Optional[str] = None,
    context: Optional[str] = None,
) -> Dict[str, Any]:
    """Mark one plan step, update Progress, and record its summary context.

    The step must exist as `### Step N -- title` in the Active Task's Plan.
    Its status is set to one of pending|in_progress|done|blocked. When
    *verification* / *result* / *context* are given, matching meta lines
    inside the step block are replaced (or appended). *context* is the
    condensed state the NEXT step needs (requirement: the agent must be able
    to continue from the journal alone when chat history is truncated).
    """
    status = (status or "done").strip().lower()
    if status not in {"pending", "in_progress", "done", "blocked"}:
        return {"ok": False, "error": f"Invalid status: {status}. "
                                      "Use pending|in_progress|done|blocked."}
    step_id = (step_id or "").strip().lower()
    m = re.match(r"^step_(\d+)$", step_id)
    if not m:
        return {"ok": False, "error": "step_id must look like 'step_1'."}

    tid = current_thread_id()
    _migrate_legacy_file(tid)
    path = task_state_path(tid)
    if not path.exists():
        ensure_res = ensure_task_state_file()
        if not ensure_res.get("ok"):
            return ensure_res
    try:
        current = path.read_text(encoding=config.DEFAULT_ENCODING)
    except OSError as e:
        return {"ok": False, "error": str(e)}
    top = _split_top_sections(current)
    active = _split_active_sections(top.get("active_task", ""))
    history = _parse_history_entries(top.get("task_history", ""))
    meta = _read_active_meta(top.get("active_task", ""))
    plan = active.get("plan", "")
    lines = plan.split("\n")

    # Find the target step block: heading line + following block until the
    # next `### Step` heading.
    target_idx = None
    for i, ln in enumerate(lines):
        if ln.strip().startswith("### Step "):
            info = _parse_step(ln)
            if info and info["id"] == step_id:
                target_idx = i
                break
    if target_idx is None:
        return {"ok": False, "error": f"Step not found in Plan: {step_id}. "
                                      "Use task_state_update(section='plan', ...) first "
                                      "or include the step as '### Step N -- title'."}

    # Replace the status in the heading.
    heading = lines[target_idx]
    heading = re.sub(r"\s*\(status:[^)]*\)", "", heading).rstrip()
    lines[target_idx] = f"{heading} (status: {status})"

    block_end = len(lines)
    for j in range(target_idx + 1, len(lines)):
        if lines[j].strip().startswith("### Step "):
            block_end = j
            break

    block = lines[target_idx + 1:block_end]
    if verification is not None:
        block = _set_meta_line(block, "verification", verification)
    if result is not None:
        block = _set_meta_line(block, "result", result)
    if context is not None:
        block = _set_meta_line(block, "context", context)
    lines[target_idx + 1:block_end] = block
    active["plan"] = "\n".join(lines).strip()

    # Regenerate Progress: mark all done steps with `[x]`.
    progress_lines: List[str] = []
    done_items = 0
    total = 0
    for ln in lines:
        s = ln.strip()
        if not s.startswith("### Step "):
            continue
        total += 1
        info = _parse_step(s)
        if info is None:
            continue
        sm = re.search(r"\(status:\s*([^)]+)\)", s)
        cur_status = sm.group(1).strip() if sm else "pending"
        if info["id"] == step_id:
            cur_status = status
        if cur_status == "done":
            mark = "[x]"
        elif cur_status == "in_progress":
            mark = "[~]"
        else:
            mark = "[ ]"
        if cur_status == "done":
            done_items += 1
        progress_lines.append(f"- {mark} Step {info['num']} - {info['title']}")
    if progress_lines:
        progress_lines.append("")
        progress_lines.append(f"Progress: {done_items}/{total} steps done.")
    active["progress"] = "\n".join(progress_lines).strip()

    task_dir = meta.get("task_dir", "")
    if not task_dir:
        # No per-task folder yet: allocate one, stored as the plain path.
        task_dir = str(_plain_task_dir_path(_allocate_next_task_dir(tid)))
    try:
        new_text = _write_journal(active, history, started=meta.get("started", ""),
                                  task_dir=task_dir, thread_id=tid)
    except OSError as e:
        return {"ok": False, "error": str(e)}
    return {"ok": True, "path": str(path), "step_id": step_id, "status": status,
            "thread_id": tid,
            "size_bytes": len(new_text.encode(config.DEFAULT_ENCODING)),
            "step_ids": extract_step_ids(active.get("plan", ""))}


def steps_missing_verification(plan_text: str) -> List[str]:
    """Return the ids of steps marked done without a verification line.

    A step marked ``done`` is a claim that the work is finished. Without a
    verification line nothing proves it, and the archive of the task would
    carry that claim forever as if it had been checked. This is the guard the
    agent sees in its injected context and in the result of the archive step:
    it names the unproven steps instead of silently accepting them.
    """
    missing: List[str] = []
    current_id = ""
    current_done = False
    current_verified = False

    def _flush() -> None:
        if current_id and current_done and not current_verified:
            missing.append(current_id)

    for ln in (plan_text or "").splitlines():
        s = ln.strip()
        if s.startswith("### Step "):
            _flush()
            info = _parse_step(s)
            current_id = info["id"] if info else ""
            sm = re.search(r"\(status:\s*([^)]+)\)", s)
            current_done = bool(sm and sm.group(1).strip().lower() == "done")
            current_verified = False
            continue
        if current_id and s.startswith("- verification:"):
            if s[len("- verification:"):].strip():
                current_verified = True
    _flush()
    return missing


def _unverified_note(plan_text: str) -> str:
    """One-line reminder naming the done steps that have no verification."""
    missing = steps_missing_verification(plan_text)
    if not missing:
        return ""
    return (
        "unverified done steps: " + ", ".join(missing)
        + " - record the command and its result with task_state_mark_step"
    )


def clear_task_state() -> Dict[str, Any]:
    """Archive the completed Active Task into Task History.

    The journal file is NEVER deleted (requirement). When there is no active
    task to archive, returns archived=False, so repeated calls are safe.
    """
    tid = current_thread_id()
    _migrate_legacy_file(tid)
    path = task_state_path(tid)
    if not path.exists():
        return {"ok": True, "path": str(path), "thread_id": tid,
                "archived": False}
    try:
        current = path.read_text(encoding=config.DEFAULT_ENCODING)
    except OSError as e:
        return {"ok": False, "error": str(e)}
    top = _split_top_sections(current)
    active = _split_active_sections(top.get("active_task", ""))
    history = _parse_history_entries(top.get("task_history", ""))
    if not _has_active_content(active):
        return {"ok": True, "path": str(path), "thread_id": tid,
                "archived": False, "history_entries": len(history)}
    meta = _read_active_meta(top.get("active_task", ""))
    unproven = steps_missing_verification(active.get("plan", ""))
    history.append(_archive_active_task(active, meta, _now_iso()))
    try:
        _write_journal({}, history, started="", thread_id=tid)
    except OSError as e:
        return {"ok": False, "error": str(e)}
    result: Dict[str, Any] = {
        "ok": True, "path": str(path), "thread_id": tid,
        "archived": True, "history_entries": len(history),
        "unverified_steps": unproven,
    }
    if unproven:
        result["warning"] = (
            "steps marked done without a verification line: "
            + ", ".join(unproven)
            + " - the archive records them as unproven work"
        )
    return result


def _clamp_text(text: str, limit: int) -> str:
    """Return *text* capped to *limit* characters with a truncation marker."""
    text = (text or "").strip()
    if limit <= 0 or len(text) <= limit:
        return text
    return text[:max(0, limit - 20)].rstrip() + "\n... [truncated]"


def _clamp_text_tail(text: str, limit: int) -> str:
    """Return *text* capped to *limit* characters, keeping its TAIL.

    Used for the task-history slice: the newest completed tasks are the ones
    a later task needs, so the cut keeps the first line (the section heading)
    plus the end of the body and marks where the middle went.
    """
    text = (text or "").strip()
    if limit <= 0 or len(text) <= limit:
        return text
    head, _, body = text.partition("\n")
    marker = "... [truncated]\n"
    room = max(0, limit - len(head) - len(marker) - 2)
    return head + "\n" + marker + body[-room:].lstrip("\n") if room else head


def _plan_facts_text(plan: str, limit: int) -> str:
    """Return step headings plus the freshest context/result facts of a plan.

    All ``### Step`` headings are always kept so the progress stays
    readable; the step meta facts are emitted newest-first within *limit*
    (older ones are replaced by an omitted marker), so a grown plan never
    hides the most recent facts from the model.
    """
    budget = max(400, int(limit or 0))
    lines = (plan or "").split("\n")
    headings = [ln.rstrip() for ln in lines if ln.strip().startswith("### Step ")]
    facts = [ln.strip() for ln in lines
             if ln.strip().startswith("- context:") or ln.strip().startswith("- result:")]
    reserve = sum(len(h) + 1 for h in headings) + 80
    kept: List[str] = []
    used = 0
    for ln in reversed(facts):
        if used + len(ln) + 1 > max(0, budget - reserve):
            break
        kept.append(ln)
        used += len(ln) + 1
    parts: List[str] = list(headings)
    if len(kept) < len(facts):
        parts.append(f"... [omitted {len(facts) - len(kept)} older step facts]")
    parts.extend(reversed(kept))
    text = "\n".join(parts)
    if len(text) > budget:
        # Safety net: keep the TAIL - the freshest facts live at the end.
        text = "... [truncated]\n" + text[-max(0, budget - 20):]
    return text


def _compact_digest(path: Path, meta: Dict[str, str], active: Dict[str, str],
                    entries: List[Dict[str, str]], thread_id: str = "") -> str:
    """Return a compact working-state digest for task_state_read(compact=True).

    Holds the goal, the progress counter, the handoff facts, the freshest
    plan facts and the last completed task, each capped by a small budget.
    Meant for cheap state restoration after context truncation; the full
    journal always stays on disk.
    """
    parts: List[str] = ["COMPACT TASK STATE:"]
    parts.append(f"thread_id: {thread_id or current_thread_id()}")
    parts.append(f"task_state_file: {path}")
    task_dir = (meta.get("task_dir") or "").strip()
    if task_dir:
        parts.append(f"task_dir: {task_dir}")
    plan = active.get("plan", "") or ""
    step_ids = extract_step_ids(plan)
    if step_ids:
        done = len(re.findall(r"\(status:\s*done\)", plan))
        parts.append(f"steps: {done}/{len(step_ids)} done ({', '.join(step_ids)})")
    goal = _clamp_text(active.get("task", ""), 500)
    if goal:
        parts.append("")
        parts.append("### Goal")
        parts.append(goal)
    progress = _clamp_text(active.get("progress", ""), 300)
    if progress:
        parts.append("")
        parts.append("### Progress")
        parts.append(progress)
    handoff = _clamp_text(active.get("handoff", ""), 1200)
    if handoff:
        parts.append("")
        parts.append("### Handoff")
        parts.append(handoff)
    if plan:
        fits = len(plan) <= 1500
        facts = plan if fits else _plan_facts_text(plan, 1500)
        parts.append("")
        parts.append("### Plan" if fits else "### Plan (condensed, freshest facts kept)")
        parts.append(facts)
    if entries:
        last = entries[-1]
        parts.append("")
        parts.append("### Last completed")
        parts.append(f"- task: {(last.get('task') or '')[:160]}")
        if last.get("finished"):
            parts.append(f"- finished: {last['finished']}")
    parts.append("")
    parts.append("- note: compact digest; call task_state_read() for the full journal")
    return "\n".join(parts)


def task_state_for_context(max_history: int = 3) -> Optional[str]:
    """Return a compact block for injection into the LLM context.

    The block starts with the meta info (thread id + journal path) required
    by the prompt, followed by the active task rendered as: meta lines
    (started/updated/task_dir) first, then sections in the canonical order
    Task -> Progress -> Handoff -> Plan -> Analysis -> Requests (Architecture
    last), then the most recent Task History entries. Returns None when the
    journal is missing (the feature must never break the agent loop).
    Every section is capped by its own budget (see _CONTEXT_BUDGETS), so the
    freshest facts survive even for a grown journal; MAX_STATE_CHARS stays
    as the outer hard cap.
    """
    tid = current_thread_id()
    _migrate_legacy_file(tid)
    path = task_state_path(tid)
    if not path.exists():
        return None
    try:
        content = path.read_text(encoding=config.DEFAULT_ENCODING)
    except OSError:
        return None
    if not content.strip():
        return None
    top = _split_top_sections(content)
    header = (
        "CURRENT TASK STATE:\n"
        f"thread_id: {tid}\n"
        f"task_state_file: {path}\n"
        "note: sections below are budgeted; task_state_read() returns the full journal\n"
    )
    meta = _read_active_meta(top.get("active_task", ""))
    active = _split_active_sections(top.get("active_task", ""))
    parts: List[str] = []
    meta_lines: List[str] = []
    for key in ("started", "updated", "task_dir"):
        value = (meta.get(key) or "").strip()
        if value:
            meta_lines.append(f"- {key}: {value}")
    has_real = any(
        (active.get(k) or "").strip() not in ("", _NOT_SET_MARKER)
        for k in _SECTION_KEYS
    )
    def _render_section_body(key: str, value: str) -> str:
        """Budgeted section body: small values verbatim, grown ones clamped.

        The Plan section keeps every step heading and the freshest
        context/result facts (see _plan_facts_text) so the newest state is
        never pushed out of the injection by a grown journal.
        """
        value = (value or "").strip()
        if not value:
            return _NOT_SET_MARKER
        budget = _CONTEXT_BUDGETS.get(key, 1200)
        if key == "plan" and len(value) > budget:
            return _plan_facts_text(value, budget)
        return _clamp_text(value, budget)

    if meta_lines or has_real:
        parts.append("## Active Task")
        parts.append("")
        parts.extend(meta_lines)
        if meta_lines:
            parts.append("")
        for key in _CONTEXT_ORDER:
            parts.append(f"### {_SECTION_TITLES[key]}")
            parts.append("")
            parts.append(_render_section_body(key, active.get(key, "")))
            parts.append("")
        for key in sorted(set(_SECTION_KEYS) - set(_CONTEXT_ORDER)):
            parts.append(f"### {_SECTION_TITLES[key]}")
            parts.append("")
            parts.append(_render_section_body(key, active.get(key, "")))
            parts.append("")
        unverified = _unverified_note(active.get("plan", ""))
        if unverified:
            parts.append(f"> {unverified}")
            parts.append("")
    entries = _parse_history_entries(top.get("task_history", ""))
    if entries:
        parts.append("## Recent Task History")
        parts.append("")
        for entry in entries[-max_history:]:
            parts.append(f"### Completed - {(entry.get('task') or '')[:120]}")
            if entry.get("finished"):
                parts.append(f"- finished: {entry['finished']}")
            if entry.get("completed_steps"):
                parts.append(f"- completed_steps: {entry['completed_steps']}")
            if entry.get("plan"):
                parts.append(f"- plan: {entry['plan'][:600]}")
            if entry.get("summary"):
                parts.append(f"- summary: {entry['summary'][:800]}")
            parts.append("")
    body = "\n".join(parts)
    limit = max(200, MAX_STATE_CHARS - len(header))
    if len(body) > limit:
        # The task history is the ONLY record of what earlier tasks produced,
        # so it must not be the part that gets dropped first. Cut the active
        # part alone and keep the history slice whole; when the history alone
        # exceeds its own reserve, keep its TAIL - the freshest completed
        # tasks, which is what a later task most often needs.
        marker = "\n## Recent Task History\n"
        cut = body.rfind(marker)
        if cut < 0:
            body = body[:limit] + "\n... [truncated]"
        else:
            active_part, history_part = body[:cut], body[cut:]
            history_part = _clamp_text_tail(history_part, _HISTORY_CONTEXT_BUDGET)
            room = max(0, limit - len(history_part) - len("\n... [truncated]"))
            if len(active_part) > room:
                active_part = active_part[:room] + "\n... [truncated]"
            body = active_part + history_part
    return header + body
# ─── Runtime handoff (run registry -> child journal) ─────────────────────────

#: Marker prefix of the paragraph the run registry appends to a child journal.
#: A journal written by the model carries no such marker, so its presence is
#: what makes the write idempotent: a run that finishes twice (a cancel racing
#: the finish) must not append the same outcome a second time.
RUNTIME_HANDOFF_MARKER = "Runtime outcome"


def _runtime_handoff_block(*, run_id: str, status: str, stop_reason: str,
                           error_code: str, steps_used: int, summary: str,
                           pending: List[str], retryable: bool,
                           finished_at: str) -> str:
    """Render the one paragraph a finished run leaves in its journal."""
    lines = [
        f"### {RUNTIME_HANDOFF_MARKER} (run {run_id or '<none>'})",
        f"- status: {status or 'unknown'}",
        f"- stop_reason: {stop_reason or '(none)'}",
        f"- error_code: {error_code or '(none)'}",
        f"- steps_used: {int(steps_used or 0)}",
        f"- retryable: {'yes' if retryable else 'no'}",
        f"- finished: {finished_at or _now_iso()}",
    ]
    if summary:
        lines.append("- summary: " + summary.strip()[:1500])
    if pending:
        lines.append("- pending:")
        lines.extend("  - " + str(item) for item in pending[:20])
    return "\n".join(lines)


def record_runtime_handoff(thread_id: str, *, run_id: str = "",
                           goal: str = "", status: str = "",
                           stop_reason: str = "", error_code: str = "",
                           steps_used: int = 0, summary: str = "",
                           pending: Optional[List[str]] = None,
                           retryable: bool = True,
                           finished_at: str = "") -> Dict[str, Any]:
    """Write the outcome of a delegated run into that run's own journal.

    A child keeps a journal only when it decides to: a run that was told to
    work read-only, or one that crashed before its first ``task_state_init``,
    leaves an empty file behind. The parent then cannot tell "did nothing"
    from "did everything but never wrote it down", and the documented handoff
    channel - read the child journal - silently answers nothing.

    This function closes that gap from the runtime side: whatever the child
    did or did not record, the registry appends how the run ENDED. It never
    overwrites what the child wrote - the paragraph is appended to ``Handoff``
    and the write is skipped when the same run already recorded its outcome.

    Args:
        thread_id: the CHILD thread whose journal receives the paragraph.
        run_id: identifies the record, so a repeated finish is a no-op.
        goal: used as the journal task line when the child left it empty.
        status / stop_reason / error_code / steps_used / summary / pending:
            the outcome, exactly as the parent receives it.
        retryable: whether the same call could plausibly succeed again.
        finished_at: ISO timestamp of the finish; defaults to now.

    Returns the tool-style dict with ``wrote`` telling whether the file
    actually changed. Best effort by design: a journal is an aid, so an
    unreadable or unwritable file answers ``ok: False`` instead of raising.
    """
    tid = (thread_id or "").strip()
    if not tid:
        return {"ok": False, "wrote": False,
                "error": "record_runtime_handoff needs thread_id"}

    path = task_state_path(tid)
    active: Dict[str, str] = {}
    history: List[Dict[str, str]] = []
    started = ""
    task_dir = ""
    if path.exists():
        try:
            content = path.read_text(encoding=config.DEFAULT_ENCODING)
        except OSError as exc:
            return {"ok": False, "wrote": False, "path": str(path),
                    "error": str(exc)}
        top = _split_top_sections(content)
        active_block = top.get("active_task", "")
        active = _split_active_sections(active_block)
        history = _parse_history_entries(top.get("task_history", ""))
        meta = _read_active_meta(active_block)
        started = meta.get("started", "")
        task_dir = meta.get("task_dir", "")

    marker = f"{RUNTIME_HANDOFF_MARKER} (run {run_id or '<none>'})"
    if marker in (active.get("handoff") or ""):
        return {"ok": True, "wrote": False, "path": str(path),
                "thread_id": tid, "reason": "already recorded"}

    task_line = (active.get("task") or "").strip()
    if task_line in ("", _NOT_SET_MARKER):
        active["task"] = (goal or "").strip() or "Delegated run " + (run_id or "")

    block = _runtime_handoff_block(
        run_id=run_id, status=status, stop_reason=stop_reason,
        error_code=error_code, steps_used=steps_used, summary=summary,
        pending=list(pending or []), retryable=bool(retryable),
        finished_at=finished_at,
    )
    existing = (active.get("handoff") or "").strip()
    if existing in ("", _NOT_SET_MARKER):
        active["handoff"] = block
    else:
        active["handoff"] = existing + "\n\n" + block

    try:
        _write_journal(active, history, started=started or _now_iso(),
                       task_dir=task_dir, thread_id=tid)
    except OSError as exc:
        return {"ok": False, "wrote": False, "path": str(path),
                "error": str(exc)}
    return {"ok": True, "wrote": True, "path": str(path), "thread_id": tid,
            "size_bytes": path.stat().st_size if path.exists() else 0}


# ─── Journal retention (pruning empty and orphaned journals) ──────────────────

#: Journals younger than this are never pruned. A journal is scaffolded before
#: the task starts, so a fresh empty file is the normal state of a dialog that
#: has only just opened; removing it would only make the scaffold reappear on
#: the next step. The age of a file is the only signal that a dialog is done.
PRUNE_MIN_AGE_DAYS = 7

#: Marks the thread id of a delegated run: ``<parent thread>__s<run prefix>``.
#: The parent's journal is the only reader of a child journal, which is what
#: makes a child without a parent safe to remove.
SUBAGENT_MARKER = "__s"

#: Set by the first :func:`prune_task_state_journals_once` call of a process.
_PRUNE_DONE = False

#: Statuses the run registry writes into a journal when a delegated run has
#: ended. A journal without one belongs to a run that may still be working.
TERMINAL_RUN_STATUSES = frozenset({
    "done", "failed", "cancelled", "timeout", "max_steps", "awaiting_input",
})


def _journal_is_empty(path: Path) -> Optional[bool]:
    """Tell whether a journal file holds nothing worth keeping.

    A journal is empty when the Active Task carries no real content AND the
    Task History lists no completed task. Returns ``None`` when the file is
    not a journal at all or cannot be read: a file whose format is unknown
    must be left alone, because "unparseable" is not the same as "empty".
    """
    try:
        content = path.read_text(encoding=config.DEFAULT_ENCODING)
    except OSError:
        return None
    if "# Task State Journal" not in content:
        return None
    try:
        top = _split_top_sections(content)
        active = _split_active_sections(top.get("active_task", ""))
        history = _parse_history_entries(top.get("task_history", ""))
    except Exception:
        return None
    return not _has_active_content(active) and not history


def _journal_is_finished(path: Path) -> bool:
    """True when a delegated run recorded a terminal outcome in its journal.

    Used for an ORPHAN only - a journal whose parent is gone. Such a file is
    an archive of a run that already ended, and the parent that would read it
    no longer exists. A run that never recorded an outcome is NOT finished:
    its work may still be in progress, so the file is kept.
    """
    try:
        content = path.read_text(encoding=config.DEFAULT_ENCODING)
    except OSError:
        return False
    match = re.search(r"### Runtime outcome.*?^- status:\s*(\S+)",
                      content, re.S | re.M)
    if not match:
        return False
    return match.group(1).strip().lower() in TERMINAL_RUN_STATUSES


def _parent_journal_name(thread: str) -> str:
    """Return the parent journal file name of a delegated run, or ``""``."""
    parent = (thread or "").partition(SUBAGENT_MARKER)[0]
    if not parent or parent == thread:
        return ""
    return f"{TASK_STATE_PREFIX}{parent}{TASK_STATE_SUFFIX}"


def _parent_journal_present(thread: str, directory: Path, parent_name: str) -> bool:
    """Tell whether the parent journal of a delegated run still exists.

    Orphan detection must look beyond the scanned folder: with the default
    layout every journal lives in the folder of its OWN dialog, so the parent
    is a sibling folder rather than a sibling file. The scanned folder is
    checked first - that covers a caller keeping all journals in one place,
    and the legacy runtime folder - then the parent's own resolved path.
    """
    if (directory / parent_name).is_file():
        return True
    parent = (thread or "").partition(SUBAGENT_MARKER)[0]
    if not parent:
        return False
    try:
        return task_state_path(parent).is_file()
    except Exception:
        return False


def prune_task_state_journals(
    directory: Optional[Path] = None,
    max_age_days: int = PRUNE_MIN_AGE_DAYS,
    dry_run: bool = False,
) -> Dict[str, Any]:
    """Remove journal files that no reader will ever open again.

    The agent scaffolds a journal for every thread it serves, so a long-lived
    install accumulates one file per dialog and one per delegated run, most of
    which stay empty forever. Two kinds are removable:

    * an EMPTY journal - no Active Task content and no Task History entry -
      whose dialog has not been touched for *max_age_days*;
    * the journal of a delegated run whose PARENT journal is gone, when that
      run recorded a terminal outcome: the parent is the only reader of a
      child journal, so a finished run behind a missing parent is an archive
      nobody can open.

    A file is never removed when it is younger than *max_age_days*, when the
    journal belongs to the live dialog, when it is not a journal at all, or
    when a delegated run has no recorded outcome yet. Deleting an empty parent
    does NOT make its children orphans in the same pass: orphan detection uses
    the folder as it was at scan time, so a cascade needs a second pass at
    least a threshold later - by then the run has either finished or is long
    gone, never mid-work.

    Args:
        directory: folder to scan; defaults to ``config.TASK_STATES_DIR``.
        max_age_days: minimum age of a removable file, in days.
        dry_run: report what WOULD be removed without deleting anything.

    Returns:
        A report with ``scanned`` / ``removed`` / ``kept`` counts,
        ``freed_bytes``, the removed file names (capped) and ``dry_run``.
        A scan failure answers ``ok: False`` with the reason instead of
        raising: retention is housekeeping and must never break a caller.
    """
    base = Path(directory) if directory is not None else config.TASK_STATES_DIR
    report: Dict[str, Any] = {
        "ok": True, "directory": str(base), "scanned": 0, "removed": 0,
        "kept": 0, "freed_bytes": 0, "removed_files": [],
        "dry_run": bool(dry_run), "error": "",
    }
    try:
        entries = sorted(base.iterdir())
    except FileNotFoundError:
        return report
    except OSError as exc:
        report["ok"] = False
        report["error"] = str(exc)
        return report

    try:
        live_thread = current_thread_id()
    except Exception:
        live_thread = ""
    cutoff = time.time() - max(0, int(max_age_days)) * 86400

    for path in entries:
        name = path.name
        if not path.is_file():
            continue
        if not (name.startswith(TASK_STATE_PREFIX) and name.endswith(TASK_STATE_SUFFIX)):
            continue
        report["scanned"] += 1
        thread = name[len(TASK_STATE_PREFIX):-len(TASK_STATE_SUFFIX)]
        if thread == live_thread:
            report["kept"] += 1
            continue
        try:
            stat = path.stat()
        except OSError:
            report["kept"] += 1
            continue
        if stat.st_mtime > cutoff:
            report["kept"] += 1
            continue

        parent_name = _parent_journal_name(thread)
        orphan = bool(parent_name) and not _parent_journal_present(
            thread, base, parent_name)
        empty = _journal_is_empty(path)
        if empty is None:
            report["kept"] += 1
            continue
        removable = empty or (orphan and _journal_is_finished(path))
        if not removable:
            report["kept"] += 1
            continue

        if not dry_run:
            # A journal older than the threshold is still writable by another
            # process - a resumed dialog or a background child. Re-reading its
            # mtime right before the unlink closes the window between the
            # emptiness check and the removal: if anything touched the file in
            # between, the timestamps differ and the file is kept.
            try:
                if path.stat().st_mtime != stat.st_mtime:
                    report["kept"] += 1
                    continue
            except OSError:
                report["kept"] += 1
                continue
            try:
                path.unlink()
            except OSError:
                report["kept"] += 1
                continue
        report["removed"] += 1
        report["freed_bytes"] += stat.st_size
        if len(report["removed_files"]) < 50:
            report["removed_files"].append(name)
    return report


def _journal_directories() -> List[Path]:
    """Every folder that can hold journals.

    The default layout keeps each journal in the folder of its own dialog
    (``<DATA_DIR>/history/<tid>/task_states``), so the sweep has to walk the
    dialog folders of the data dir. The runtime folder is still scanned: it
    holds the journals written before the move until a write migrates them,
    and it keeps whatever a newer install leaves there.

    A caller that redirected the journal storage (a test isolating one run, a
    maintenance script) gets exactly that folder and nothing else - scanning
    the real data dir behind its back would delete files it never meant to
    touch.
    """
    override = _journal_base_override()
    if override is not None:
        return [override]

    dirs: List[Path] = []
    try:
        from core.paths import HISTORY_DIR
        root = Path(HISTORY_DIR)
        if root.is_dir():
            dirs.extend(sorted(
                child / "task_states" for child in root.iterdir()
                if (child / "task_states").is_dir()
            ))
    except Exception:
        pass
    runtime = Path(config.TASK_STATES_DIR)
    if runtime not in dirs:
        dirs.append(runtime)
    return dirs


def prune_task_state_journals_once(
    directory: Optional[Path] = None,
    max_age_days: int = PRUNE_MIN_AGE_DAYS,
) -> Dict[str, Any]:
    """Run the retention sweep at most once per process.

    Retention is a cold-start concern: running it on every agent step would
    rescan folders that did not change since the previous step. The flag is
    per process, so a Streamlit rerun does not repeat the scan either.

    Without *directory* the sweep covers every journal folder - the project
    runtime dir and one per empty-state dialog - and returns one aggregated
    report. An explicit *directory* scans just that folder, which is what a
    test or a maintenance call needs.
    """
    global _PRUNE_DONE
    if _PRUNE_DONE:
        return {"ok": True, "skipped": True, "removed": 0, "scanned": 0}
    _PRUNE_DONE = True

    if directory is not None:
        return prune_task_state_journals(directory=directory,
                                         max_age_days=max_age_days)

    total: Dict[str, Any] = {
        "ok": True, "skipped": False, "directories": 0, "scanned": 0,
        "removed": 0, "kept": 0, "freed_bytes": 0, "removed_files": [],
        "errors": [],
    }
    for folder in _journal_directories():
        report = prune_task_state_journals(directory=folder,
                                           max_age_days=max_age_days)
        total["directories"] += 1
        for key in ("scanned", "removed", "kept", "freed_bytes"):
            total[key] += int(report.get(key) or 0)
        for name in report.get("removed_files") or []:
            if len(total["removed_files"]) < 50:
                total["removed_files"].append(name)
        if not report.get("ok"):
            total["errors"].append(report.get("error") or str(folder))
    total["ok"] = not total["errors"]
    return total


# SPDX-FileCopyrightText: 2026 SagaAI Platform, Deinekin T.V.
# SPDX-License-Identifier: PolyForm-Noncommercial-1.0.0
