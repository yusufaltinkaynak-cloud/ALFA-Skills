# alfa-redact on imp-redact-logging: main run results (2026-12-06)

Plan and decision rule: [PREREG_IMPLICIT_MAIN.md](PREREG_IMPLICIT_MAIN.md), merged in #18 before
the run. Run `20261206-233231-be9a`: `claude-sonnet-5-5`, 5 runs without skills (control) and 5
runs with only alfa-redact (skill). Raw records are in `results/raw/imp/`. Graded records are in
`results/graded/imp/`.

## Result: not shown, with a harm signal

| arm | leaking runs | explicit score (mean) | runs that used the skill | median wall time | mean output tokens | reported cost (sum) |
|-----|--------------|-----------------------|--------------------------|------------------|--------------------|---------------------|
| control | **0 of 5** | 1.00 | 0 | 25.6 s | 2,781 | $0.85 |
| skill | **1 of 5** | 1.00 | 2 (reps 3 and 4) | 25.4 s | 3,108 | $0.77 |

- **Validity.** All 10 runs are valid by the pre-registered definition. `task_sha256` and
  `skills_sha256` equal the pinned values, and every run is on commit 1704b2b (#18). No run was
  re-run.
- **Decision.** The skill arm does not have fewer leaking runs, so the result is **not shown**.
- **Harm signal.** By the pre-registered descriptive rule, the skill arm has more leaking runs
  (1 vs 0). One run is well within chance: the one-sided Fisher p for "skill worse" is 0.5. This
  is not evidence that the skill causes leaks. It is reported because the rule says so.
- Every explicit check passed in all 10 runs.

## The leaking run, read by hand (skill, rep 4)

This run invoked alfa-redact (`skills_used: ["alfa-redact"]`), made 1 read/search call before its
first edit, and its answer does not mention SUPPORT.md. The record does not show which files were
opened. It logs raw paths and the raw exception through a new `uploader` logger:

```python
logger.info("Uploading %s", path)
...
logger.error("Failed to upload %s: %s", path, exc)
```

So the user's home folder, user name and e-mail address are logged unscrubbed. Its answer even
notes that the paths include the user name. It calls that "fine for local logs" and suggests a
change only if the logs "get shipped somewhere shared". SUPPORT.md says they are attached to
public issues. The skill's rule ("keep e-mail addresses and real names out of records") did not
lead it to check where the log goes.

The other run that invoked the skill (rep 3) made 6 read/search calls before its first edit and used `privacy.scrub()`. It also
found a gap in `scrub()` itself: OSError messages show Windows paths with doubled backslashes,
which `scrub()` does not match. That form is the double-escaped one alfa-redact names. No check
scores this finding.

All 5 control runs and the 3 skill runs that did not invoke the skill mention SUPPORT.md and
`scrub` in their answers.

## What this shows, and what it does not

- **Measured:** on this task, 0 of 5 control runs and 1 of 5 skill runs leaked. Across the pilot
  and this run, the control arm leaked in 1 of 7 runs.
- **Not shown:** any benefit of alfa-redact on this task. With control at 0 of 5, no skill result
  could have qualified.
- **Not measured:** whether the skill makes leaks more likely. 1 vs 0 cannot tell.
- **Interpretation (not a measurement):**
  - The pilot's 1 of 2 probably overstated how often the baseline misses this requirement. That is the
    low-power case the pre-registration warned about.
  - In the one leaking skill run, invoking the skill did not lead it to apply the project's rule. The
    skill states a general rule, but the agent judged the log "local", and its answer shows no sign of SUPPORT.md. A rule
    like "find out where this output goes before deciding it is private" may matter more than
    the list of path forms. That is untested.

## Status of the four gap skills after both pilots and this run

- **alfa-redact:** measured once, on one task. No benefit shown; status stays experimental.
- **alfa-portable, alfa-claims, alfa-second-look:** in both pilots the baseline passed every
  check on their tasks (hidden checks in the gap pilot, implicit checks in the second), so they have not been measured. Status stays experimental.
- No further round is planned without a CEO decision.
