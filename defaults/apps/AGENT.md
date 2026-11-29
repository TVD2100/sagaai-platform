# apps/ - where new projects of this installation live

This folder holds the projects created for this SagaAI installation. One
subfolder is one project: a self-contained code base with its own files,
tests and documentation, and the folder a dialog selects as its workspace
when it works on that project.

This file is a starting note, not a contract. Edit or replace it freely -
the platform copies it only when the file is missing and never overwrites
your version.

## Why the folder exists

A new project is created in exactly one place, and that place is here, next
to the platform code rather than inside another project. Keeping projects in
one known root means an employee can find them without guessing, and no
project ends up nested inside an unrelated one.

## Creating a project

The developer agent creates a project with the workspace tools, not with a
shell command:

1. `current_install()` returns the `apps_dir` field - the absolute path of
   this very folder. That field, not a remembered path, is the source of
   truth: `DATA_DIR` may point somewhere else, and the projects still belong
   here.
2. Look at the subfolders that already exist, so an existing project is
   reused instead of duplicated under a second name.
3. Derive a short, descriptive, lowercase English slug with underscores
   (`quiz_bank`, `image_tools`, `ledger_api`). The slug is the folder name,
   so it becomes part of every path on disk.
4. `set_workspace("<apps_dir>/<slug>")` creates the folder and selects it.
   The call is what makes the directory; a separate `mkdir` is unnecessary
   and a project folder created any other way bypasses the selection guard.

## Rules

- One folder, one project. Do not put two unrelated code bases into one
  subfolder, and do not spread one project across several top-level folders.
- Never create an `apps/` folder inside a project. A nested `apps/` looks
  like the install root and sends later searches to the wrong place.
- The folder name is the project name. Renaming a project means moving its
  folder and updating whatever references the old path, so pick the slug
  once and deliberately.
- Build caches, virtual environments and scratch files belong inside the
  project, not at this level: this root stays a list of projects.
- Do not delete this folder. Removing it does not delete the projects, but it
  breaks the path recorded for every dialog that worked here; the platform
  recreates the folder on the next start, empty and without this note.

## What is not here

This folder is runtime content of the installation, not part of the
published platform: it is excluded from version control and from the update
manifest, so nothing placed here is shipped to other installations. Platform
files that new installs must receive go into `defaults/` in the source tree
instead, where they are versioned and published like every other bundled
file.
