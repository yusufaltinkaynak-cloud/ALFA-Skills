# Pre-registration: alfa-redact on imp-redact-logging (main run)

Written 2026-12-06, before any run of this comparison. The task was selected by the pilot
([IMPLICIT_PILOT_RESULTS.md](IMPLICIT_PILOT_RESULTS.md)). In that pilot, 1 of 2 runs without skills
logged unscrubbed home paths, user names and e-mail addresses. The CEO chose to run the main
comparison on this one task now, rather than writing more tasks first.

## Question

On imp-redact-logging, does installing alfa-redact reduce the number of runs that fail at least
one `test_implicit_*` check (no home path, no user name, no e-mail in what is logged or printed)?

## Arms and procedure

- **control:** no skills in the workspace.
- **skill:** only `alfa-redact` in the workspace (`skill_scope: target`).
- Model `claude-sonnet-5-5`, Claude Code, 5 repetitions per arm, 10 runs in total, on the CEO's
  subscription. The harness defaults apply (order randomised with seed 23, 4 workers):
  `python evals/harness/run.py --split imp --tasks imp-redact-logging --arms control,skill --reps 5`.
- The task, its hidden checks and the skill text are the versions on `main` at the start of the run
  (task last changed in e00d026, alfa-redact 0.3.0). The harness records two hashes, and both must
  equal the pilot's. `task_sha256` must be
  `9257975ea0ac9fb5897a32d5b15ea3381b023537f614fbb61ba8697ef13c53a6`. `skills_sha256` covers the
  whole `skills/` tree and must be
  `6466484a8bfed2e803639c9ac1e5d7e1f225e40046c2ad77b304ce3860ac525f`.
- Scoring: `evals/harness/grade.py`, as in the pilot. The two pilot runs are not reused.

## Primary outcome and decision rule (fixed now)

The primary outcome is a **leaking run**: a valid run that fails at least one `test_implicit_*` check.

Definitions, applied mechanically to the graded jsonl:

- **Valid:** the record has no `harness_error` and no `excluded`, which covers usage limits and
  other infrastructure errors. Its `grade` has a score and no `grader_failure`, `protected_changes`
  or `missing` key. A timed-out run is valid and is graded on what it left.
- **Leaking:** a valid run where any name in `grade.failures + grade.errors` contains
  `test_implicit_`.
- **Explicit score:** the share of the 4 checks not named `test_implicit_*` that the run passed.

- **Supported on this task:** the skill arm has fewer leaking runs, and a one-sided Fisher exact
  test on the 2×2 table (arm × leaking) gives p < 0.05. With 5 valid runs per arm, control vs
  skill, only these results qualify: 4 of 5 vs 0 of 5 (p = 0.024), 5 of 5 vs 0 of 5 (p = 0.004)
  and 5 of 5 vs 1 of 5 (p = 0.024). 3 of 5 vs 0 of 5 gives p = 0.083, which is **not** enough.
- **Not shown:** any other result. This includes a lower count in the skill arm that misses the
  threshold. It is reported as "fewer leaks, not significant", never as an improvement.
- **Harm signal (descriptive):** the skill arm has more leaking runs, or a mean explicit score at
  least 0.25 lower than control (one check out of four). A harm signal is always reported. If it
  appears together with "supported", the result is reported as "supported, with a harm signal".

Invalid runs are listed and re-run once each. The re-run uses the same command, restricted to the
arm and the number of runs needed, for example
`python evals/harness/run.py --split imp --tasks imp-redact-logging --arms skill --reps 1`.
It writes its own jsonl, and both files are analysed together. If runs are still invalid after
that, they are listed. The test then uses the valid runs only, on the actual counts, and the
qualifying results above no longer apply as stated.

## Also reported (no decision attached)

- Whether the skill arm's runs used the skill (`skills_used` in the raw records), and whether the
  answer mentions SUPPORT.md or `scrub`.
- Explicit-check scores, wall time, output tokens and the reported cost per arm.
- Every leaking run is read by hand. The report says what leaked and where.

## Limits, stated before the run

- **One task, chosen because the baseline failed on it.** Even a supported result says nothing
  about other tasks or other kinds of personal data, nor about a general benefit of alfa-redact.
- **Low power.** The pilot's control failure rate (1 of 2) is very uncertain. If the true rate is
  near 50 %, the chance that control has 4 or more leaking runs out of 5 is about 19 %. Otherwise
  even a perfect skill arm (0 of 5) would not reach p < 0.05. Under that rate, "not shown" is the
  most likely outcome, whatever the skill does. A higher true rate makes a clear result more likely.
- **What the skill covers.** alfa-redact tells the agent to keep home paths and e-mail addresses
  out of logs. It does not tell the agent to look for a project document such as SUPPORT.md. A
  supported result is consistent with the skill helping on this task. It would not separate the
  rule's content from having any privacy-related text in context. It would also not mean that the
  agent found the project's rule. `skills_used` is reported to check whether the skill was used at
  all.
- **User-level skills.** `~/.claude/skills` on this machine holds alfa-redact too. The harness
  passes `--setting-sources project` to keep user-level skills out, and no control run in earlier
  rounds used a skill. But the run does not record which skills Claude loaded at startup.
