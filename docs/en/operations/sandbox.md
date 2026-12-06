---
type: Reference
language: en
title: Sandbox and command confirmation
description: SagaAI isolation profiles, what each one isolates, the settings matrix, the confirmation flow and the run journal.
tags: [sandbox, security, isolation, reference]
---

# Sandbox and command confirmation

[Русский](../../ru/operations/sandbox.md) · [English](sandbox.md) · [中文](../../cn/operations/sandbox.md)

Two independent mechanisms:

- The **sandbox** decides what the running code can reach.
- The **confirmation gate** decides whether to ask before a dangerous operation.

Removing one does not remove the other.

## Profiles

The isolation scale: `none` → `process` → `os` → `container` → `remote`.

| Profile | Level | File system | Network | Environment | Timeout |
| --- | --- | --- | --- | --- | --- |
| `read_only` | os | Project read only | No | Filtered | 120 s |
| `workspace_write` (the default) | os | Write to the project + HOME/TMPDIR | No | Filtered | 300 s |
| `network` | os | Write to the project + `/tmp` | Yes | Filtered | 300 s |
| `legacy_process` | process→os | According to the user's rights | Yes | Filtered | 300 s |
| `off` | none | According to the user's rights | Yes | **The platform environment** | 300 s |

### What each provider isolates

| Provider | FS | Network | PID | What it does NOT isolate |
| --- | --- | --- | --- | --- |
| `process` | ❌ | ❌ | Process group | Isolates nothing, only strips the environment |
| `seatbelt` (macOS) | ✅ | ✅ | ❌ | Signals, ptrace, exec |
| `bwrap` (Linux) | ✅ | ✅ | ✅ | - |
| `wsl` | Depends on the distribution | Depends | - | If bwrap is unavailable, the Windows disks are fully visible |
| `container` | ✅ | ✅ | ✅ | Only the mounted paths |

### The `legacy_process` peculiarity

The `legacy_process` profile has no isolation ceiling, so the policy chooses the
**strongest available provider** ≥ `process`. On a machine with `seatbelt` or
`bwrap` it runs under `os`. The only true "no isolation" is `off`.

### Secret protection in isolated profiles

`seatbelt` and `bwrap` forbid reading: `*.db`, `*.pem`, `*.key`, `.env`, the
directories `personal/`, `connectors/`, `keys/`, `certs/`, `services/`,
`system_prompts/`, and also `~/.ssh`, `~/.aws`, `~/.gnupg`, `~/.netrc`,
`~/.config/gcloud`, `~/Library/Keychains`, `~/.sagaai`.

With `off` these prohibitions **do not apply**.

## The settings matrix

| `env_isolation` | `chat_sandbox` | `sandbox_profile` | Result |
| --- | --- | --- | --- |
| `true` | `true` | empty | `workspace_write` |
| `true` | `true` | `read_only` | `read_only` |
| `true` | `true` | `network` | `network` |
| `true` | `true` | `legacy_process` | `legacy_process` (the strongest provider) |
| `true` | `true` | `off` | `off` |
| `true` | `true` | an unknown name | **Refusal** - the profile name is not guessed |
| `true` | `false` | any | `off` |
| `false` | any | ignored | `off` |

If a provider of the required level or the required capabilities is absent, the
run **refuses** rather than being silently weakened.

## The confirmation gate

### Classification

Three levels: `safe`, `confirm`, `blocked`.

**The deny floor - 9 rules**, blocked in any configuration:

- `rm -rf /`, `rm -rf ~`, `rm -rf $HOME`, `rm -rf /*`
- `rm -rf --no-preserve-root`
- `mkfs*`
- `dd ... of=/dev/sd|nvme|disk|hd|mmcblk`
- `> /dev/sd|nvme|...`
- `curl ... | sh`, `wget ... | sh`
- `shutdown`, `reboot`, `halt`, `poweroff`, `init 0`, `init 6`
- the fork bomb `:(){ :|:& };:`
- `find / -delete`, `find / -exec rm`

The floor is checked **before** the gate and independently of it. Matching is by
text, including comments.

**Confirm - 18 shell rules and 14 python rules**: deleting files, changing
permissions, installing packages, managing services, `sudo`, network utilities,
`eval`, `pickle.load`, sockets, `ctypes` and the like.

**Safe - 85 command names**: `echo`, `ls`, `cat`, `grep`, `git`, `python`,
`pytest`, `ruff`, `node`, `npm`, `make`, `sqlite3`, `mkdir`, `cp`, `mv` and
others.

### The list form versus a string

| Form | Verdict | Reason |
| --- | --- | --- |
| `subprocess.run(["pytest", ...])` | Safe | An argument list, the name is in the allow-list |
| `subprocess.run("pytest ...", shell=True)` | Confirm | A string can carry a pipeline and a redirect |
| `subprocess.run(["rm", ...])` | Confirm | The name is in the deny-list |
| `subprocess.run(["sh","-c","rm -rf /"])` | Blocked | The floor matches the literal |

A list of 49 names is forbidden even in the list form: `rm`, `shred`, `dd`,
`mkfs`, `chmod`, `chown`, `sudo`, `curl`, `wget`, `nc`, `ssh`, `iptables`,
`systemctl`, `reboot`, `apt-get` and others.

### The confirmation flow

1. The arguments and the script content are analysed.
2. Floor → a refusal with no options.
3. The gate is off → it runs.
4. The gate is on → the ticket is checked:
   - `allow` → it runs;
   - `deny` → the refusal `denied_by_user`;
   - no ticket → **parking**: the run gets a waiting status, and Allow / Deny
     buttons appear in the interface.

The ticket lifecycle: the TTL is **300 seconds** by default (a maximum of 3600),
bound to the operation fingerprint. A fingerprint mismatch deletes the ticket.

### Headless and subagents

A subagent has no human nearby. An operation that requires confirmation does
**not hang** it: it receives the refusal `confirmation_required` and rewrites the
action without confirmation or reports the blocker.

The deny floor is checked in headless mode exactly as everywhere else.

## The run journal

The `sandbox_runs` table records **every** scheduled launch, including a refusal.

| Field | Contents |
| --- | --- |
| `tool`, `profile`, `isolation`, `provider` | What was launched and how |
| `request_fingerprint` | sha256 of the tool, argv, cwd, env names, code |
| `thread_id`, `workspace` | Where |
| `limits_json` | The limits applied |
| `denied`, `ok`, `returncode`, `timed_out`, `cancelled`, `error` | The outcome |
| `log_path` | The path to the log file |
| `stdout_tail`, `stderr_tail` | The last 4000 characters **unedited** |

The retention period: 30 days, but no more than the 5000 newest rows.

**The journal does not allow reconstructing what exactly was executed**: the argv
and the code are not stored in it, only the fingerprint.

## Resource limits

| Limit | Default |
| --- | --- |
| Timeout | 300 s |
| Memory | 2048 MB |
| CPU | 300 s |
| Processes | 64 |
| Output | 64,000 bytes |
| File | 256 MiB |

The limits can only be **lowered** relative to the profile: a tool cannot ask for
more.

## Related sections

- [Security](security.md)
- [Configuration](configuration.md)
- [Employees](../platform/orchestrators.md)
- [Delegation](../agents/delegation.md)
