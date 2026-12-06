---
type: Explanation
language: en
title: Security
description: The SagaAI threat model without embellishment - what is protected, what is not, which defaults are dangerous and what to do.
tags: [security, threat-model, explanation]
---

# Security

[Русский](../../ru/operations/security.md) · [English](security.md) · [中文](../../cn/operations/security.md)

This section describes **what is protected and what is not**. It is written so
that the reader can make a decision, not so that they can feel reassured.

## The main principle

An autonomous agent means code execution and network requests initiated by a
model. A model can be wrong. That is why protection is built not on trust in the
model but on boundaries around it.

Four independent mechanisms:

| Mechanism | What it restricts |
| --- | --- |
| Working-folder boundaries | Where the agent can write |
| The confirmation gate | Whether to ask before a dangerous command |
| The sandbox | What the process can reach |
| Data sanitization | What counts as an instruction and what as data |

It is important not to confuse them: removing one does not remove the others.

## What is genuinely protected

| Area | Protection |
| --- | --- |
| API keys and passwords | Fernet encryption, the key in `~/.sagaai/` with mode 0600 |
| API tokens | Stored only as SHA-256, shown once |
| The interface password | Encrypted in the database; constant-time comparison |
| Token brute force | Throttling: 10 failures per minute from one IP |
| Updates | An Ed25519 signature; the `stable` channel refuses without a valid signature |
| The marketplace | The `index.json.sig` and `entity.json.sig` signatures are checked before download |
| Paths | The tools do not go outside the working folder |
| ZIP installation | Path traversal protection, size limits |
| Destructive commands | The deny floor: some commands are blocked in any configuration |
| Prompt injection | Untrusted content is marked and is not executed |
| Secrets in output | Redaction on result return and in the log file |

## What is NOT protected

This is the most important list on the page.

### The confirmation gate is off by default

`chat_safety_mode` defaults to **`false`**. In the chat and for subagents only the
deny floor works. Through the HTTP API the default is, conversely, `true`.

**The practical consequence:** the same employee works with the gate off in the
interface and with the gate on through the API.

### "Full access" = no OS boundary

With `env_isolation=false` the profile forcibly becomes `off`: the `process`
provider isolates neither the file system, nor the network, nor processes. The
file prohibitions on reading secrets **do not apply** in this mode.

The platform environment, including the provider keys, is passed into the child's
environment. Only the master encryption keys are excluded from it.

Printed secrets are stripped from the tool result and the log file - but **not**
from the tail of the output stored in the `sandbox_runs` journal.

### The command classifier is regular expressions

This is not AST parsing and not behavioural analysis. Consequences:

- A module alias bypasses the analysis: `sp.Popen(["rm","-rf","/"])` is
  recognised as safe.
- The allow-list judges only the first element of argv: `["git","reset","--hard"]`,
  `["find",".","-delete"]`, `["tar","--remove-files",...]`,
  `["python","-c","<any code>"]` - all are considered safe.
- The floor is matched by text, including comments: a script with the comment
  `# rm -rf /` is blocked entirely.
- Obfuscation is trivial: `rm -rf ${HOME}`, `rm -rf .`, `rm -rf -- /` are not
  covered by the regular expressions.
- The analysis is truncated at 1,000,000 characters.

### The journal stores an unredacted tail of the output

`sandbox_runs.stdout_tail` and `stderr_tail` are written **without redaction**. A
secret accidentally printed by a command settles in the database for up to 30
days.

The log files `logs/sandbox/*.log` are never cleaned by anything.

### Resource limits are weak outside Linux

| OS | What is applied |
| --- | --- |
| Linux | `RLIMIT_CPU`, `RLIMIT_FSIZE`, `RLIMIT_AS` |
| macOS | `RLIMIT_CPU`, `RLIMIT_FSIZE` |
| Windows | nothing |

`max_processes` is not applied through rlimit: a fork bomb is contained only by
the regex floor or by the container's `--pids-limit`.

### Other

- The file write tools (`propose_file`, `apply_patch`, `write_doc`) are outside
  the dangerous-command scanner.
- The orchestrator's custom functions are not analysed on the merits.
- The isolation marker is an ordinary environment variable: the child's code can
  rewrite it.
- A child does not inherit the parent's profile - it takes the configuration of
  its own employee.
- The sandbox panel allows selecting "full access" without checking the
  availability of the providers.

## The threat model

| Threat | Reaction |
| --- | --- |
| The model executes a dangerous command | The floor blocks some; the rest is the gate (if enabled) |
| Prompt injection from a file or a web page | The content is marked as data and is not executed |
| A secret leak in the output | Redaction in the result and the log; **not** in the journal |
| An API token leak | Stored as a hash; revocation is immediate (within 5 s) |
| An update substitution | An Ed25519 signature |
| A catalog entity substitution | A signature before download |
| Leaving the working folder | Path checks |
| Token brute force | Throttling by IP |
| A MITM on the API | **Not protected**: there is no TLS, a proxy is needed |

## Recommendations

1. **Enable the confirmation gate** if the agent works with files and code.
2. **Do not enable full access** without understanding the consequences.
3. **Keep `SAGAAI_VERIFY_TLS=true`.** For a corporate proxy use
   `REQUESTS_CA_BUNDLE` rather than disabling verification.
4. **Put a TLS proxy** in front of the HTTP API if it is reachable from outside
   localhost.
5. **Enable the interface password** if port 8501 is reachable over the network.
6. **Restrict the token scope** to specific employees.
7. **Check the sandbox journal** after working with untrusted content.
8. **Do not give the agent a working folder** containing secrets if full access
   is enabled.

## Related sections

- [Sandbox](sandbox.md) - profiles, the matrix, the confirmation flow
- [Configuration](configuration.md) - the keys that affect security
- [API authentication](../api/authentication.md)
- [SECURITY.md](../../../SECURITY.md) - the policy and vulnerability reporting
