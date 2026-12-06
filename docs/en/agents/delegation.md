---
type: Reference
language: en
title: Delegation
description: Subagents in SagaAI - tools, limits, background runs, questions to the parent, resuming and cancellation.
tags: [delegation, subagents, orchestration, reference]
---

# Delegation

[Русский](../../ru/agents/delegation.md) · [English](delegation.md) · [中文](../../cn/agents/delegation.md)

An employee can hand part of the work over to another employee. This is called
delegation, and the agent that was launched is a **subagent** (or child).

## Why

- **Parallel research.** Several agents study different parts of the project at
  the same time.
- **Context isolation.** The child gets its own history and does not clutter
  the parent's.
- **Separation of roles.** Researcher, executor, verifier.

## Rights

Who may delegate to whom is set on the **"Delegation"** tab in the employee's
settings: check boxes for employees and assistants.

By default delegation is allowed one level deep, and assistant calls are closed
until explicitly permitted.

The built-in **Universal-Agent** is available by default: its right lives in a
separate flag, so new employees get an executor without configuration. The flag
is cleared by a separate check box above the employee list, and the common list
is not rewritten.

> A revoked right disappears both from the prompt and from the runtime check: an
> agent that cannot be used is not advertised to the model.

## Tools

| Tool | What it does |
| --- | --- |
| `spawn_agent` | Launches a subagent; blocking or in the background |
| `subagent_status` | The state of one run or of the whole tree |
| `subagent_result` | The final text, artifacts and resources of a finished run |
| `read_subagent_state` | The subagent's journal: plan, progress, open questions |
| `read_subagent_thread` | The subagent's conversation |
| `resume_subagent` | Continuing from the stopping point |
| `cancel_subagent` | Stopping a run |
| `sleep` | Waiting for an event in the tree |
| `invoke_assistant` | A single assistant call without a tool loop |
| `verify_result` | Verification of a result by an independent verifier |

## Limits

| Limit | Default |
| --- | --- |
| Tree depth | 1 level |
| Concurrent runs | 5 |
| Steps per child | 300 |
| Runs per tree | 64 |
| Child time budget | no more than an hour |
| Token ceiling | configurable |

The step ceiling is deliberately higher than real work: a long run must be cut
short by the time budget, not by the counter.

Stopping the dialog also cancels the child runs.

## Background runs

```
spawn_agent(background=true)
```

Returns the `run_id` immediately. The child works in its own thread, while the
dialog keeps working and receives a completion notice as a hidden system line at
the nearest step.

**While a run is unfinished, there is no result.** `subagent_result` answers
`ready=false` and the current state. Partial work presented as a result looks
like success and is therefore worse than an explicit error.

`wait_seconds` (up to 30 s) allows a ready result to be collected in the same
step.

## Dialog with a subagent

A child sometimes lacks the context it needs. It asks a question with the
`ask_parent` tool and **pauses**: the same run, the same journal, the files
already written stay in place, the `run_id` does not change.

- The question is visible in the feed as an expanded block marked "subagent
  question", with answer options, "what is done" and "where it is stuck".
- A line "awaiting answer: N" appears at the top of the dialog.
- There is no direct channel "human → subagent": your decision first goes to
  the employee, which passes it on with the `answer_child` tool.
- The answer continues **the same** task from the stopping point.

| Parameter | Default |
| --- | --- |
| Question rounds per task | 5 |
| Waiting period | 15 minutes |

The wait survives a page reload: the question and the record lie on disk. A late
answer does not revive the run.

## Resuming

`resume_subagent` continues the work from where the child stopped: finished
steps are not redone, created files are not overwritten, the tree and the
counters are inherited.

The chain of continuations is limited: a repeated continuation hits
`resume_chain_limit` instead of spinning forever.

## Verifying a result

A fan-out returns several results in one step but does not verify them.

```
verify_result(run_id, criteria)
```

Launches the assigned verifier agent and returns a verdict:

| Verdict | Meaning |
| --- | --- |
| `passed` | The result matches the criteria |
| `failed` | It does not match |
| `inconclusive` | Verification was not possible - this is **not** a success |

The verifier is independent because it **does not see** the executor's
conversation and reasoning - otherwise the check would turn into agreement with
it. It receives the summary, the artifacts, the error code and the run counters;
it opens the file contents itself.

Parsing the answer is conservative: `passed` next to remarks counts as a
failure, and an unparsed answer counts as `inconclusive`. The verifier run
itself cannot be verified.

The verifier is assigned on the "Delegation" tab by a separate right: the slug
does not have to be in the list of callable agents, and while no verifier is
assigned, the tool is not shown at all.

## Diagnostics

| Failure source | Code | Retryable |
| --- | --- | --- |
| An exception inside the child loop | `internal_error` | No |
| A provider failure | `provider_error` | Yes |
| The time budget expired | `timeout` | - |
| Out of steps | `max_steps` | - |

Run records survive a process restart. An abandoned run is recognised as
`failed` by a stale heartbeat, a foreign process or a vanished pid.

## Constraint for a subagent

A subagent has no human nearby, so an operation that requires confirmation does
not hang it: it receives a refusal and rewrites the action without confirmation
or reports the blocker.

## Transcripts

The child's conversation is not written to the common database: every step is
appended as a line to
`<history>/<parent>/subagents/<child>/transcript.jsonl`. A write of one child
does not block reading other dialogs, and a process crash damages at most the
last line.

Old segments are compressed into `.gz` and read transparently. Cleanup by
default only shows the plan: it compresses cold segments and trims the segments
of the quietest threads, but never touches the active file.

## Related sections

- [Employees](../platform/orchestrators.md)
- [DevAgent](dev-agent.md)
- [Memory](memory.md)
