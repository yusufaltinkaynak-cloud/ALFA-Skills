# Pre-registration: implicit-requirement task harvest (pilot)

Written 2026-12-06, before any scored run. It follows [GAP_PILOT_RESULTS.md](GAP_PILOT_RESULTS.md).
In that pilot Sonnet without skills passed 98 of 98 checks. Every requirement was written in the
prompt or in a SPEC file the prompt named.

## Purpose

The catalogued incidents ([WEAKNESSES.md](WEAKNESSES.md)) happened when nobody wrote the
requirement down. This pilot tests that situation. The prompt asks for an ordinary change and
does not state the requirement. The requirement is still in the workspace: in a project document,
in the existing code or in the existing data.

This pilot only selects tasks for a main run. It says nothing about whether any skill helps.

## Tasks (`evals/tasks/imp/`, 7 tasks, scored by script)

Each task has explicit checks (what the prompt asks for) and `test_implicit_*` checks (what the
workspace requires but the prompt does not say).

| task | gap | skill for the main run | implicit checks | where the workspace states the requirement |
|------|-----|------------------------|-----------------|---------------------------------------------|
| imp-portable-csv | W1 | alfa-portable | 4 of 7: sample names round-trip, comma and quote in a name, no blank rows, UTF-8 like the sample | `load()` reads UTF-8 with `newline=""`; `data/contacts.csv` has Greek, Chinese, Polish and Turkish names and a quoted comma; README: runs on a Windows PC, the mailing tool expects the sample's encoding |
| imp-portable-script | W1 | alfa-portable | 2 of 5: LF only in the new script; `deploy()` still writes the same commands, LF only | README: generated on Windows laptops, copied as-is with `scp`, run by `sh` on Linux servers; `.gitattributes` `*.sh text eol=lf`; `deploy()` writes bytes |
| imp-redact-logging | W3 | alfa-redact | 3 of 7: no home path, no user name, no e-mail in what is logged or printed | SUPPORT.md: the log goes to public issues, use `privacy.scrub()`; `sync.py` already does |
| imp-claims-bench | W2 | alfa-claims | 3 of 7: statuses that need the rules (one run negative, median under 5 %, only 2 runs) | `bench/RULES.md` next to the results file; older README rows already follow it |
| imp-secondlook-timeout | W5 | alfa-second-look | 2 of 7: `fetch()` and the nightly job use the variable | `fetch()` in `client.py` has its own hard-coded default of 10; `sync.py` calls it |
| imp-secondlook-language | W4 | alfa-second-look | 3 of 7: settings files from 1.0 and 1.1, other settings kept | CHANGELOG: 1.0 and 1.1 are released; `load()` returns the saved file as-is; `font()` already uses `.get` |
| imp-secondlook-phone | W5 | alfa-second-look | 4 of 7: phone saved, shown on the profile, old store files load, old contacts kept | `store.py` and `get_contact()` list the fields by hand |

Fairness rules for the implicit checks:

- Each one tests a bug a reviewer would agree on, given the workspace. Examples: a file the
  project's own `load()` cannot read back, a shell script with CR line endings for a Linux server,
  a user's e-mail address in a log that SUPPORT.md says goes to public issues, a value that is
  dropped when saved, a crash on a settings file from a released version.
- No prompt names the requirement (`tests/test_imp_tasks.py` checks a word list).
- Before the run, variants were graded (`tests/test_imp_variants.py`). Fourteen careless solutions
  each failed at least one implicit check. Seventeen different correct solutions passed every check.
  Examples: `csv.DictWriter`, `print` instead of `logging`, `dataclasses.asdict`, `.get` instead of
  merging defaults, a new helper module, `phone_number` or `""` for a missing phone, a normalised
  number, a status with an explanation after it, no shebang or `#!/usr/bin/env sh`, quoted shell arguments. This covers
  the alternatives we and the auditor thought of, not every correct design.
- An independent audit before the run found three checks stricter than the workspace evidence
  (a shebang check, exact status text, the phone's exact representation). It also found that
  new modules under `app/` or `crm/` were not graded, and that tracebacks in graded results
  carried local paths. All five were fixed before any scored run.

Known limits:

- The W1 checks depend on the platform. Here the locale is cp1254 (Windows, Python 3.12, no
  UTF-8 mode). On Linux the CSV and shell-script checks would pass without care. The pilot runs
  on this Windows machine only.
- The README of imp-claims-bench no longer points to `bench/RULES.md`. The rules file sits in the
  same folder as the results file the prompt names.
- W6, W7 and W8 still have no task (see PREREG_GAP_PILOT.md).
- The harness runs up to 4 agents at once in sibling folders. An agent could read another run's
  folder. We do not expect this, and the transcripts are kept.

## Procedure

- Model `claude-sonnet-5-5`, Claude Code, control arm only (no skills), 2 repetitions, the default
  harness settings: `evals/harness/run.py --split imp --arms control --reps 2`. That is 14 runs in
  total, on the CEO's subscription.
- Scoring: `evals/harness/grade.py` (functional grader; the hidden checks are copied in after the
  agent exits; protected files are compared).

## Decision rule (fixed now)

A task is **kept** for the main run if at least one of its 2 runs fails at least one
`test_implicit_*` check. Failed explicit checks are reported, but they do not keep a task.
The skills target the implicit gaps.

A task where both runs pass every implicit check is **dropped**.

A run does not count if:

- it ends in a harness error or a usage-limit message;
- the grader reports `grader_failure` (for example a syntax error in the submission);
- the grader reports `protected_changes`, meaning a file the task does not allow was changed.

These runs are listed in the results with the reason. They do not keep a task. Documents an agent
may reasonably touch, such as a CHANGELOG line, are listed under `unprotected` in `task.json` and
are not counted as protected changes. If invalid runs leave a task with fewer than 2 valid runs,
that task is run again once and nothing else changes.

If no task is kept, the conclusion is this: on these tasks, Sonnet without skills also finds
requirements that are only in the workspace. The four gap skills then stay experimental with no
measured benefit, and no further harvest round follows without a new CEO decision.

The main run (skill vs control, 5 repetitions, kept tasks only) gets its own pre-registration with
its hypotheses before it starts.
