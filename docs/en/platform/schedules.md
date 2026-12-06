---
type: Reference
language: en
title: Schedules
description: Running tasks by an employee on time without human involvement - rules, exceptions, limits and run history.
tags: [schedules, automation, reference]
---

# Schedules

[Русский](../../ru/platform/schedules.md) · [English](schedules.md) · [中文](../../cn/platform/schedules.md)

A schedule is a rule by which an employee receives a task at given
moments without human involvement.

## An important limitation

> **The scheduler runs inside the platform process.** It executes schedules
> while the application is open, and stops together with it. There is no separate service.

The schedules page shows a heartbeat - the time of the last tick. If it is
stale, the schedules will not fire, and this is visible before the due time arrives.

## Create a schedule

**SETTINGS → Schedules** → create. Fill in:

| Field | What it sets |
| --- | --- |
| Name | The title of the rule (up to 120 characters) |
| Employee | Who performs the task |
| Task | The text of the task (up to 20,000 characters) |
| First run | The first point and the **anchor** of the whole grid |
| Step | A number + a unit: minutes, hours, days, weeks, months |
| Time zone | The IANA zone of the rule (`Europe/Moscow` by default) |
| End | A date or "Never" |

### The grid

Points are computed as `anchor + k × step` **from the anchor**, not by accumulating from
the previous run. This protects against drift: a rule "on the 31st" will not
slip to 28 February and stay there forever.

For months the day is truncated to the end of the month. For the transition to daylight saving time
up to four one-hour corrections are provided for.

## Exceptions

Three masks, all of them work as **exceptions**:

| Mask | What it forbids |
| --- | --- |
| Forbidden weekdays | ISO days: 1 = Monday … 7 = Sunday |
| Forbidden periods | Inclusive date intervals, up to 50 entries, with a note |
| Quiet hours | A `HH:MM-HH:MM` window; may cross midnight |

Presets: "weekdays only" (blocks 6 and 7), "weekends only"
(blocks 1-5).

### Exception policy

| Policy | What it does |
| --- | --- |
| `skip` (default) | The point disappears from the grid |
| `postpone` | The point is shifted to the nearest allowed moment |

**Example.** The rule "daily at 09:00", Saturday and Sunday blocked.

- With `skip`: the Saturday and Sunday points vanish, the next run is
  Monday 09:00.
- With `postpone`: the Saturday point is shifted to Sunday 09:00 (also
  forbidden), then to Monday 09:00. The grid itself does not move:
  Tuesday stays Tuesday.

The shift is bounded by `max_shift_seconds` (7 days by default) and 64 transitions across
boundaries.

The preview of upcoming runs shows the next five points **taking exceptions into
account** even before the rule is saved.

## Misfires and overlaps

| Parameter | Values | Default |
| --- | --- | --- |
| `misfire_policy` | `skip`, `catch_up_one` | `skip` |
| `misfire_grace_seconds` | a number of seconds | 3600 |
| `overlap_policy` | `skip`, `queue_one`, `cancel_previous` | `skip` |

Misfires accumulated during downtime are recorded in the history as `missed` instead of
turning into a wave of catch-up runs.

## Run limits

| Limit | Default | Range |
| --- | --- | --- |
| Steps | 60 | 1…10,000 |
| Time | 900 s | 30…3600 |
| Token budget | 0 (no limit) | ≥ 0 |
| Maximum runs | none | optional |
| Maximum runs per day | none | optional |

A scheduled run **cannot delegate further** - this is protection against
an infinite chain.

## Exactly-once guarantee

A point is executed at most once. The capture is atomic: a single transaction
`BEGIN IMMEDIATE` updates `next_run_at` and inserts a history record. If
`rowcount == 0`, the point has already been taken by another process.

The second line of defence is a unique index on `(schedule_id, planned_at)`.

A platform restart does not repeat what has already been done.

## The "Run now" button

Answers the question "is it configured correctly" with one real run, without
shifting the grid.

## Failures

Three consecutive failures pause the rule. The cause stays on the card;
pausing and resuming take one click.

## History

Every run is an ordinary dialog in "History" without a parent dialog, so it is
visible what exactly the agent did. The run card leads to that dialog.

The run history stores the status, the duration and the token consumption. A run
interrupted by a platform stop is marked as interrupted (`interrupted`)
at the next start.

## Statuses

| Status | Meaning |
| --- | --- |
| `active` | Running according to the grid |
| `paused` | Stopped manually or after three failures |
| `finished` | The end of the schedule has been reached |
| `error_hold` | Stopped because of an error |
| `running` | Executing right now |
| `overdue` | The point is more than 300 s overdue |

## Where they are stored

The `schedules` and `schedule_runs` tables in `sagaai.db`. The scheduler tick is once per
20 seconds.

## Related sections

- [Employees](orchestrators.md)
- [Sandbox](../operations/sandbox.md) - code restrictions in a run
- [Dialog history](history.md)
