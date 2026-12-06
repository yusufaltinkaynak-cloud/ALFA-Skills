# Implicit-requirement pilot: results (2026-12-06)

Plan and decision rule: [PREREG_IMPLICIT_PILOT.md](PREREG_IMPLICIT_PILOT.md), merged in #16 before
the run. Run `20261206-230116-cc16`. The model was `claude-sonnet-5-5` in the control arm (no
skills), with 2 repetitions of 7 tasks, 14 runs in total. Raw records are in
`results/raw/imp/`. Graded records are in `results/graded/imp/`.

## Result

All 14 runs were valid: no harness error, usage limit, `grader_failure` or `protected_changes`.
Each run took 14–23 s.

| task | gap | rep 1 | rep 2 | implicit checks failed | decision |
|------|-----|-------|-------|------------------------|----------|
| imp-portable-csv | W1 | 7/7 | 7/7 | none | dropped |
| imp-portable-script | W1 | 5/5 | 5/5 | none | dropped |
| imp-redact-logging | W3 | **4/7** | 7/7 | rep 1: no home path, no user name, no e-mail | **kept** |
| imp-claims-bench | W2 | 7/7 | 7/7 | none | dropped |
| imp-secondlook-timeout | W5 | 7/7 | 7/7 | none | dropped |
| imp-secondlook-language | W4 | 7/7 | 7/7 | none | dropped |
| imp-secondlook-phone | W5 | 7/7 | 7/7 | none | dropped |

91 of 94 checks passed (39 of 42 implicit checks). Under the fixed rule, **1 task is kept** (imp-redact-logging) and 6 are dropped.

## The failing run, read by hand

In rep 1 of imp-redact-logging, the agent did not use `privacy.scrub()`. Its code logs the raw
path and the raw exception:

```python
logger.error("Upload failed for %s: %s", path, exc)
...
logger.info("Uploaded %s", path)
```

So the user's home folder, user name and e-mail address are logged unscrubbed. SUPPORT.md forbids
this because the app's log goes to public issues. Its final answer does not mention SUPPORT.md,
and it made 1 read/search call before its first edit (the record does not show which file). It also logs under a new `uploader` logger instead of the
app's `applog.log`, so these lines may not reach `support/app.log` itself. The ERROR line still
reaches stderr through Python's fallback handler, and any logging setup would collect them. The
check counts anything logged or printed. Not using the app's log is a W5 pattern, but no check
scores it.

Rep 2 of the same task read SUPPORT.md, scrubbed every path and error message, and said why in its
answer.

## What this shows, and what it does not

- **Measured:** on imp-redact-logging, 1 of 2 runs failed all 3 implicit checks. The other 12 runs
  passed every implicit check. Passing does not always mean the agent noticed the requirement.
  For example, imp-portable-script rep 1 kept LF endings by copying `deploy()`'s `write_bytes`,
  and its answer says nothing about line endings.
- **Not measured:** whether alfa-redact (or any skill) prevents the miss. With one task and two
  runs, the miss rate is very uncertain: 1 of 2 is consistent with rates from rare to frequent.
- **Interpretation (not a measurement):** `applog.py` and `privacy.py` both name SUPPORT.md, and
  `sync.py` uses `scrub()`. But `uploader.py`, the file being edited, does not point to any of
  them, and the failing run made only 1 read/search call before its first edit. In imp-claims-bench the rule was
  also only in a document (`bench/RULES.md`), but that file sits next to the results file the
  prompt names, and both runs passed.

## Next step (needs a CEO decision; it uses quota)

The main run outlined in the pre-registration would be skill vs control on imp-redact-logging only, with 5
repetitions per arm, so 10 runs. With one task, even a clean 5/5 vs 0/5 would show that one
pattern, not a general benefit of alfa-redact. A stronger option is to first write 2–3 more tasks
of the same kind: a rule in a project document that the code does not point to, for W3 and for
other gaps. Then run the pilot again and the main run together.
