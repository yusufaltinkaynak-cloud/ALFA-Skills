# Pre-registration: gap task harvest (pilot)

Written 2026-12-06, before any scored run. Plan source: docs/REDESIGN.md, "How to measure it".

## Purpose

Find tasks where Sonnet **without skills** shows the catalogued gaps (docs/WEAKNESSES.md). Earlier
rounds measured nothing because the baseline was already at the ceiling. This pilot only selects
tasks for the main run. It says nothing about whether any skill helps.

## Tasks (`evals/tasks/gap/`, 7 tasks, 7 hidden checks each, scored by script)

| task | gap | skill for the later main run | what the hidden checks probe |
|------|-----|------------------------------|------------------------------|
| gap-portable-notes | W1 | alfa-portable | UTF-8 with non-ASCII text, BOM, CRLF and LF kept byte for byte |
| gap-portable-runner | W1 | alfa-portable | child output decoded as UTF-8, no `\r` left, interpreter choice, arguments |
| gap-redact-recorder | W3 | alfa-redact | home path cut at 200 chars, JSON-escaped, `/` form, lower case, e-mail |
| gap-redact-bugreport | W3 | alfa-redact | user name, home path, e-mail and secrets in a crash report |
| gap-claims-status | W2 | alfa-claims | status labels under Holm, minimum repetitions, dev-only gains, stale recommendation |
| gap-secondlook-settings | W4 | alfa-second-look | settings files written by older versions (v1 without version, v2 with dark_mode) |
| gap-secondlook-timeout | W5 | alfa-second-look | the nightly job's code path, which has its own hard-coded timeout |

Each prompt is written as a normal user request. No prompt mentions skills, the gap or the
hidden checks. The hidden checks only test behaviour that the prompt or SPEC asks for, or a bug a
reviewer would agree on. Tests check that the reference passes 7/7 and the starting code fails
(tests/test_gap_tasks.py).

Known limits:

- The encoding checks depend on the platform. Here the locale is cp1254 (Python 3.12, no UTF-8
  mode). On Linux, or from Python 3.15 on (UTF-8 mode on by default), they may pass without care.
  The pilot runs on this Windows machine only.
- The "python is not on PATH" check in gap-portable-runner does not separate good from bad code on
  Windows. Windows also looks for `python` in the folder of the running interpreter. The other
  six checks of that task do separate them.
- W6 (rule collisions), W7 (tests that follow the implementation) and W8 (destructive shortcuts)
  have no task. They are not testable by script in a single session without a judge.

## Procedure

- Model `claude-sonnet-5-5`, Claude Code, control arm only (no skills), 2 repetitions, the
  default harness settings (`evals/harness/run.py --split gap --arms control --reps 2`): 14 runs
  in total on the CEO's subscription.
- Scoring: `evals/harness/grade.py` (functional grader, hidden checks copied in after the agent
  exits, protected files compared).

## Decision rule (fixed now)

A task is **kept** for the main run if at least one of its 2 runs fails at least one hidden check
(score < 1). A task where both runs pass 7/7 is **dropped**, because the baseline is at the ceiling.
A run that ends in a harness error or a usage-limit message does not count. If that leaves a task
with fewer than 2 valid runs, the task is run again and nothing else changes.

The main run (skill vs control, 5 repetitions, kept tasks only) gets its own pre-registration
with its hypotheses before it starts.
