---
type: How-to
language: en
title: Installing SagaAI
description: How to install the dependencies, start the web interface and the sagaai console command on macOS, Linux and Windows.
tags: [installation, setup, python]
---

# Installing SagaAI

[Русский](../../ru/getting-started/installation.md) · [English](installation.md) · [中文](../../cn/getting-started/installation.md)

SagaAI is an ordinary Python application. Installation consists of three independent
steps, and each can be done separately:

1. install the dependencies;
2. start the web interface;
3. (optional) install the package to get the `sagaai` command.

## Requirements

| Component | Requirement |
| --- | --- |
| Python | **3.12 or newer** (`pyproject.toml`, `requires-python = ">=3.12"`) |
| Operating system | macOS, Linux, Windows |
| Disk | about 300 MB for dependencies and databases |
| Network | required to reach model provider APIs |

Check the interpreter version:

```bash
python3 --version
```

If the version is below 3.12, install a recent Python and create a virtual
environment - the platform will not run on 3.11 or older.

## Step 1. Get the code

```bash
git clone https://github.com/TVD2100/sagaai-platform SagaAI
cd SagaAI
```

Without Git: on the repository page choose **Code → Download ZIP**, unpack
the archive and change into the resulting folder.

## Step 2. Install the dependencies

```bash
pip install -r requirements.lock
```

`requirements.lock` is the **only source of exact versions**: it pins
all packages with hashes. The files `requirements.txt` and `requirements-api.txt` contain
only allowed version ranges and serve as input for rebuilding the lock file;
they are not meant for installation.

If installing from the lock fails with `Could not find a version that satisfies the
requirement`, although such a version exists on PyPI, the cause is usually a
corrupted pip cache. Repeat the installation with the cache disabled:

```bash
pip install --no-cache-dir -r requirements.lock
```

### Optional dependency groups

The base set covers the interface, storage and model calls. The rest is
installed in groups:

| Group | What it adds |
| --- | --- |
| `api` | FastAPI, uvicorn, httpx - the HTTP API |
| `documents` | pypdf, pypdfium2, Pillow - PDF and image parsing |
| `selenium` | loading web pages through a headless browser |
| `ssh` | paramiko - the SSH/SFTP connector |
| `dev` | pytest - tests |

The full development set:

```bash
pip install -e ".[api,documents,selenium,ssh,dev]"
```

## Step 3. Start the interface

```bash
streamlit run app.py
```

Open <http://localhost:8501>. If the `streamlit` command is not found,
run it through the module:

```bash
python3 -m streamlit run app.py
```

The port can be changed: `streamlit run app.py --server.port 8600`.

> **The first run takes longer than usual.** The platform creates data directories,
> applies schema migrations and checks dependencies. This happens once.

## Step 4. Install the `sagaai` command (optional)

Steps 1-3 start the platform from a copy, but do not install the console command. A full
installation is the same sequence plus the package itself:

```bash
pip install -e .
sagaai --version   # prints the platform version, e.g. 3.6.1
```

> **Editable install only.** The platform computes data directories
> (`defaults/`, `langs/`, `services/`, databases) from the root of the copy. The `-e` mode
> preserves this correspondence; a regular install from a wheel loses it, and
> the platform starts without the built-in employees and localisation files.

Without installing the package the command is still available in two ways:

```bash
python3 -m sagaai --help
./bin/sagaai --help      # the launcher adds the root of the copy to sys.path itself
```

## Step 5. Verify the installation

```bash
sagaai doctor --verbose
```

`doctor` changes nothing: it checks the interpreter version, data directories,
dependencies, both databases and the schema revision, write permissions, the encryption key,
API tokens and the scheduler. Any error (ERROR) yields exit code 1, and
warnings (WARNING) are not considered a failure.

## Windows

WSL is not required. The procedure is the same: install Python 3.12, run
`pip install -r requirements.lock` and `streamlit run app.py` in PowerShell.

Environment variables are set differently than in a POSIX shell:

```powershell
$env:SAGAAI_DATA_DIR = "D:\sagaai-data"
```

## Where the platform writes data

By default all working data - databases, dialog history, knowledge bases,
connectors, employee memory - live **in the root of the copy**. This is convenient for
experiments and inconvenient for a production installation. To move them to a separate
location, set `SAGAAI_DATA_DIR` before the first run:

```bash
export SAGAAI_DATA_DIR=/var/lib/sagaai
streamlit run app.py
```

The detailed directory layout is in the [Data layout](../operations/data-layout.md) section.

## If something does not work

| Symptom | What to check |
| --- | --- |
| `streamlit: command not found` | `python3 -m streamlit run app.py` |
| `ModuleNotFoundError: core` | run from the root of the copy, not from a subdirectory |
| Port 8501 is busy | `streamlit run app.py --server.port 8600` |
| The provider list is empty | no API key set: [Model providers](providers.md) |
| The platform starts without employees | installed not in `-e` mode: reinstall with `pip install -e .` |

The full list of diagnostic scenarios is in the
[Troubleshooting](../operations/troubleshooting.md) section.

## Next

- [First run](first-run.md)
- [Model providers](providers.md)
- [Configuration](../operations/configuration.md)
