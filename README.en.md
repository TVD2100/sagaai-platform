# SagaAI - a platform for a team of AI employees

[Русский](README.md) · [English](README.en.md) · [中文](README.zh.md)

**SagaAI** is a harness platform that runs on your computer or server, where you
build and manage a team of AI employees: chat assistants and orchestrator agents
that work using knowledge bases (RAG), skills and connectors.

By default the platform ships with a developer agent that works autonomously or
semi-autonomously on web development, interactive applications and programs, and
a universal agent ready to help with any question.

At any moment you can create new specialised agents and assistants - just ask
the developer agent to do it.

Everything runs locally: data, dialog history, knowledge bases and agent memory
stay on your machine. Only model requests go to providers.

License - **PolyForm Noncommercial 1.0.0**: free for study, personal projects,
education and research; commercial use by separate agreement.

- **Current version:** v3.7.0 (see [status](#status))
- **Requirements:** Python 3.12+
- **Documentation:** [docs/](docs/index.md)

## Features

| | What it gives |
| --- | --- |
| 💬 **Assistants** | Chat assistants with their own prompt, model and context files |
| 👥 **Employees** | Autonomous agents with tools, instructions, skills and knowledge bases. Ready-made AI employees come from the marketplace or are created on request - just ask the developer agent |
| 🔧 **Developer agent** | Built-in DevAgent: plan → edits → tests → report, with backups and rollback. Creates new agents and assistants, RAG bases and skills on request |
| 🧠 **Subagents and delegation** | On complex tasks agents launch subagents (a swarm) and call other platform agents. Subagents talk to their parent, results optionally pass independent verification |
| 📚 **Knowledge bases** | Local search: BM25 without keys, vector and hybrid modes. The developer agent creates a base from a folder of materials, then you attach it to the right agent |
| 🧩 **Skills** | Packages of instructions and scripts that extend agents without code changes. Skills load and install from external libraries |
| 🔗 **Connectors** | MCP servers, SSH/SFTP, GitHub REST with encrypted secrets |
| ⏰ **Schedules** | Time-based task runs without a human |
| 🛒 **Marketplace** | Catalog of ready entities with signature checks and rollback: agents, assistants, skills, bases, connectors |
| 🌐 **HTTP API** | 17 routes, Bearer tokens, integration with external systems |
| ⌨ **Console** | `sagaai` for servers, cron, CI and diagnostics |

Details on every subsystem - in the [Platform section](docs/en/platform/index.md).

## Installation

### macOS and Linux

```bash
git clone https://github.com/TVD2100/sagaai-platform SagaAI
cd SagaAI
pip install -r requirements.lock
streamlit run app.py
```

### Windows: ZIP archive

No Git and no WSL needed - an archive with the code and Python is enough.

1. Download the archive: on the repository page **Code → Download ZIP**.
2. Unpack it into a folder without spaces or non-ASCII characters in the path,
   e.g. `C:\\SagaAI` - fewer surprises with path length.
3. Install Python 3.12 or newer from the
   [python.org download page](https://www.python.org/downloads/windows/),
   ticking **Add python.exe to PATH** in the installer.
4. Open PowerShell in the unpacked folder and install the dependencies:

   ```powershell
   cd C:\\SagaAI
   python -m pip install --upgrade pip
   python -m pip install -r requirements.lock
   ```

5. Start the interface:

   ```powershell
   python -m streamlit run app.py
   ```

6. Open <http://localhost:8501>.

Running through `python -m` avoids a separate `PATH` step and the PowerShell
execution policy. Environment variables in Windows are set differently than in a
POSIX shell:

```powershell
$env:SAGAAI_DATA_DIR = "D:\\sagaai-data"
```

### After start

Open <http://localhost:8501>, set a provider API key on the
**Settings → Providers** page and create your first employee.

> `requirements.lock` is the only source of exact versions. If `streamlit` is
> not found in `PATH`, use `python3 -m streamlit run app.py`
> (on Windows - `python -m streamlit run app.py`).

Full installation, including the `sagaai` console command, error breakdown and
the `sagaai doctor` check - in the
[Installation section](docs/en/getting-started/installation.md).

## Who it suits

| Audience | Scenarios |
| --- | --- |
| 🎓 Students and teachers | Learning materials, topic breakdowns, a trainer on your own notes |
| 🔬 Researchers | Literature review, data extraction from PDFs, reproducible experiments |
| 🏛️ Non-profit organisations | Requests, documents, reports, an internal knowledge base |
| 🏡 Personal projects | A team of assistants for your own tasks without commercial use |
| 💼 Teams and business | Workflows on AI employees - by separate agreement |

Terms of free use - in the [License](#license) section.

## Three ways to work

| Transport | For what | How to run |
| --- | --- | --- |
| Web interface | Everyday work | `streamlit run app.py` → port 8501 |
| HTTP API | Integration with other systems | `sagaai serve` → `127.0.0.1:8765` |
| Console | Headless server, cron, CI | `sagaai --help` |

All three go through one core, so the answer to the same request is identical
regardless of transport.

- [HTTP API reference](docs/en/api/http-api.md)
- [Console reference](docs/en/api/cli.md)

## Security

- **Secrets are encrypted** with the installation key; API tokens are stored
  only as SHA-256 and shown once.
- **The sandbox** constrains executed code; dangerous commands pass through a
  confirmation gate and some are always blocked. Access levels are configurable.
- **Data stays with you**: bases, history, memory and knowledge bases - locally.

What exactly is protected and what is not - read in the
[Security section](docs/en/operations/security.md). There is an honest list of
limitations.

## Documentation

The full guide is in the **[docs/](docs/index.md)** folder. Three languages are
available: [Russian](docs/ru/index.md), [English](docs/en/index.md),
[Chinese](docs/cn/index.md). Format - Open Knowledge Format: one file - one
topic, each section starts with `index.md`.

| Section | About |
| --- | --- |
| [Getting started](docs/en/getting-started/index.md) | Installation, first run, first employee, providers |
| [Platform](docs/en/platform/index.md) | Chat, assistants, employees, schedules, marketplace, statistics |
| [Agents](docs/en/agents/index.md) | DevAgent, delegation, memory, task journal |
| [Knowledge](docs/en/knowledge/index.md) | Knowledge bases, skills, documents |
| [Integrations](docs/en/integrations/index.md) | MCP, SSH, GitHub |
| [API and console](docs/en/api/index.md) | HTTP API, authentication, errors, CLI |
| [Operations](docs/en/operations/index.md) | Configuration, data, backups, updates, sandbox |
| [Development](docs/en/development/index.md) | Architecture, tests, CI, release |

Also in the repository root:

- [ARCHITECTURE.md](ARCHITECTURE.md) - detailed architecture description.
- [AGENT.md](AGENT.md) - conventions and constraints for developer agents.
- [SECURITY.md](SECURITY.md) - security policy and vulnerability reporting.
- [PROJECT_MAP.md](PROJECT_MAP.md) - project file map.

## Development

```bash
pip install -e ".[api,documents,selenium,ssh,dev]"
python3 scripts/ci_check.py
```

`ci_check.py` runs every quality gate - linter, types, structure budget,
manifest, dependency consistency and the whole test suite - in one process. The
same script runs in CI.

- [Architecture](docs/en/development/architecture.md)
- [Tests](docs/en/development/testing.md)
- [Continuous integration](docs/en/development/ci.md)

## Status

> ✅ **Stable release (v3.7.0).** The platform has left the prerelease status:
> behaviour, interface and data formats are fixed, and minor releases keep
> backward compatibility. Breaking changes are possible only in major versions
> and are described in the release notes.

> ⚠️ **Skill requirements.** The platform is intended for developers able to
> analyse autonomous agent actions in real time and interrupt unwanted
> operations promptly. Due to the nature of large language models - including
> hallucinations and misinterpretation of tasks - agents can cause damage. By
> using the software you accept full responsibility for the actions of AI
> agents.
>
> The software is provided "as is", without any warranties.
> [Full license text](LICENSE).

## License

SagaAI is distributed under the
**[PolyForm Noncommercial 1.0.0](LICENSE)** license (© 2026 Deinekin T.V.).

**Free for:** study and self-education, education (schools, universities -
regardless of funding), science and public research, personal and hobby
projects without commercial use, non-profit organisations (charitable
foundations, government institutions, healthcare, environmental protection).
Use, modification and distribution of the platform for these purposes are
allowed; when transferring a copy the recipient must receive the license text
and the notice `Required Notice: Copyright (c) 2026 Deinekin T.V.`

**Requires a separate agreement:** commercial use, including embedding the
platform into business processes, providing paid services on its basis and
reselling solutions.
