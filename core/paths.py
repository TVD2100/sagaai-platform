"""
core.paths - base directories for SagaAI.
Reads SAGAAI_DATA_DIR from the environment; falls back to the package directory.
No streamlit imports.
"""
import os
from pathlib import Path

# Allow overriding via environment variable for tests or deployments
_env_data = os.environ.get("SAGAAI_DATA_DIR", "")

# BASE_DIR: directory where the sagaai package lives
BASE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))

# DATA_DIR: where runtime data (DB, prompts, history) is stored
DATA_DIR: str = _env_data if _env_data else BASE_DIR

# DEFAULTS_DIR: bundled default data (orchestrators, assistants, instructions,
# services, langs, settings, skills). Deleting a file/folder here excludes the
# corresponding entity from the default import; adding one includes it.
DEFAULTS_DIR: str = os.path.join(BASE_DIR, "defaults")

SYSTEM_PROMPTS_DIR: str = os.path.join(DATA_DIR, "system_prompts")
LANGS_DIR: str          = os.path.join(BASE_DIR, "langs")
SERVICES_DIR: str       = os.path.join(BASE_DIR, "services")
HISTORY_DIR: str        = os.path.join(DATA_DIR, "history")
DB_PATH: str            = os.path.join(DATA_DIR, "sagaai.db")
DEVAGENT_DB_PATH: str   = os.path.join(DATA_DIR, "devagent.db")
RAG_BASES_DIR: str      = os.path.join(DATA_DIR, "rag_bases")
PERSONAL_DIR: str       = os.path.join(DATA_DIR, "personal")

# AGENTS_DATA_DIR: central root of the orchestrators' working-data folders.
# One subfolder per orchestrator slug (<slug>/), holding the CONTENT of the
# role's work - registries, cards, journals. The root belongs to the
# INSTALLATION, not to the project a dialog happens to work in, so an employee
# keeps its memory no matter which folder is selected, and the installation
# root stops collecting one <slug>_data folder per employee.
AGENTS_DATA_DIR: str = os.path.join(DATA_DIR, "agents_data")

# APPS_DIR: where the projects created for this installation live, one
# subfolder per project. It hangs off the package directory rather than off
# DATA_DIR, because a project keeps its place when the data folder is moved
# elsewhere (SAGAAI_DATA_DIR) and because current_install() reports this same
# path as apps_dir. The folder is not published: it is created at startup, so
# a fresh installation already has a place for its first project instead of an
# agent discovering the absence on its first attempt.
APPS_DIR: str = os.path.join(BASE_DIR, "apps")

# APPS_NOTE_NAME / APPS_NOTE_TEMPLATE: the note seeded into a fresh APPS_DIR.
# It states what the folder is for and how a project is created there. The
# template is a bundled default, so the note reaches every installation
# through the normal update while the copy itself stays editable.
APPS_NOTE_NAME = "AGENT.md"
APPS_NOTE_TEMPLATE: str = os.path.join(DEFAULTS_DIR, "apps", APPS_NOTE_NAME)

TEXT_FILE_EXTENSIONS = (".txt", ".md", ".py", ".csv")
SUPPORTED_UPLOAD_TYPES = ["txt", "md", "py", "csv", "pdf", "docx", "pptx", "xlsx"]


def ensure_apps_dir() -> bool:
    """Create the projects folder and seed its note if the note is missing.

    Idempotent and deliberately non-fatal: an installation may be read-only,
    and a folder that cannot be created must not stop the platform from
    starting. The note is written only when absent, so an edited or replaced
    one survives every later start.

    Returns:
        True when the folder exists after the call, False when it could not
        be created. The folder is also created on demand by set_workspace
        when the first project is selected.
    """
    try:
        Path(APPS_DIR).mkdir(parents=True, exist_ok=True)
    except OSError:
        return False
    note = Path(APPS_DIR) / APPS_NOTE_NAME
    if not note.exists():
        try:
            note.write_text(
                Path(APPS_NOTE_TEMPLATE).read_text(encoding="utf-8"),
                encoding="utf-8",
            )
        except OSError:
            pass  # a usable folder without the note beats a failed start
    return True


def ensure_data_dirs() -> None:
    """Create all required runtime directories if they do not exist.

    Includes the projects folder, which belongs to the installation root
    rather than to DATA_DIR and carries the seeded note.
    """
    for d in (SYSTEM_PROMPTS_DIR, LANGS_DIR, SERVICES_DIR, HISTORY_DIR, RAG_BASES_DIR,
              PERSONAL_DIR, AGENTS_DATA_DIR):
        Path(d).mkdir(parents=True, exist_ok=True)
    ensure_apps_dir()


def get_thread_dir(tid: str) -> str:
    """Return the directory path for a thread by its ID."""
    return os.path.join(HISTORY_DIR, tid)


def get_thread_file_path(tid: str, file_name: str) -> str:
    """Return the path to a file stored in a thread's files directory."""
    fname_lower = file_name.lower()
    if not (fname_lower.endswith(".txt") or fname_lower.endswith(".md")):
        file_name = f"{file_name}.txt"
    return os.path.join(get_thread_dir(tid), "files", file_name)
# SPDX-FileCopyrightText: 2026 SagaAI Platform, Deinekin T.V.
# SPDX-License-Identifier: PolyForm-Noncommercial-1.0.0
