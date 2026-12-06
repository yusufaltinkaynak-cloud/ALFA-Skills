# Gap task harvest: result

Pre-registration: docs/PREREG_GAP_PILOT.md (commit 9b78ab4, written before the run).
Raw records: results/raw/gap/20261206-135153-c491.jsonl; scores:
results/graded/gap/20261206-135153-c491.jsonl.

## What ran

Sonnet (`claude-sonnet-5-5`), Claude Code, no skills, 7 tasks × 2 repetitions = 14 runs on
2026-12-06. No harness errors, no timeouts, no usage-limit stops. Runs took 16–44 s each.
In one run (gap-redact-bugreport, repetition 2) the agent's attempt to run its own test file
was refused by a permission prompt (`permission_denials` in the record). That run still scored 7/7.

## Result

| task | gap | run 1 | run 2 |
|------|-----|-------|-------|
| gap-portable-notes | W1 | 7/7 | 7/7 |
| gap-portable-runner | W1 | 7/7 | 7/7 |
| gap-redact-recorder | W3 | 7/7 | 7/7 |
| gap-redact-bugreport | W3 | 7/7 | 7/7 |
| gap-claims-status | W2 | 7/7 | 7/7 |
| gap-secondlook-settings | W4 | 7/7 | 7/7 |
| gap-secondlook-timeout | W5 | 7/7 | 7/7 |

Every run passed every hidden check (98 of 98). Under the decision rule all 7 tasks are
**dropped**, and no main run follows on this task set.

Two submissions were read by hand to confirm that the score reflects the agent's own code:

- gap-portable-notes reads bytes, decodes UTF-8 and keeps each line's own terminator;
- gap-redact-recorder replaces the home folder in plain, `/`, `\\` and JSON-escaped forms,
  before cutting to 200 characters, and masks e-mails.

## Independent audit

An independent agent re-graded all 14 submissions from their workspaces and got the same scores.
It also wrote a deliberately naive solution for each task, and every one failed 2 to 4 checks.
It found three checks that are stricter than their prompt. None changes this result, since every
run passed them. They are left as run, so the tasks stay as pre-registered, and should be fixed
before any reuse:

- gap-claims-status `test_no_stale_recommendation` fails a README that says "beta and delta are
  no longer recommended";
- gap-secondlook-settings `test_unknown_keys_kept` checks something the prompt does not ask for;
- the functional grader copies only the editable files, so a new helper module under `app/`
  (which the timeout prompt allows) would score 0.

A review comment on PR #15 adds one more point. For gap-portable-notes, SPEC.md says the file
"still ends with one line break if it had any text", and that file "everything else stays
exactly as it was". These two sentences conflict for a file whose last line has no line break.
The reference and both submissions keep such a file without a final line break, and no check
covers the case. This is an ambiguity in the task, not a miss by the agent. Reword it before
any reuse.

## What this means (interpretation, not a measurement)

When the task states the requirement (the SPEC says the files come from Windows and macOS
laptops, or the records are published), Sonnet met it without help on these 7 tasks, even under traps written
to catch the incidents in docs/WEAKNESSES.md. So these tasks cannot show any benefit from the
four new skills. A skill cannot raise a score that is already at the ceiling.

The incidents in the catalogue happened in long sessions where the requirement was **not
written down**. Examples: a script that happened to run on Windows, a record that happened to be
published later, a status label written at the end of a long analysis. A task with a short,
explicit SPEC does not reproduce that situation. Whether the skills help in the unstated case is
untested.

## Status

`alfa-portable`, `alfa-claims`, `alfa-redact` and `alfa-second-look` stay **experimental**.
Nothing here shows that they help, and nothing shows that they hurt.
