# Pre-registration: round 3, deliverable quality without score caps

Written 2026-12-04, committed before any round-3 run. Skills are unchanged since round 2
(`skills_sha256` is recorded per run).

## Why

Round 2 scores were mostly at the ceiling, and the optimizer score was capped at a
100× speed-up. Looking at the deliverables after round 2 (exploratory, not
pre-registered) showed a difference the score hid: on Sonnet with short prompts the
optimizer skill produced code about 3× faster than without it on one task
(~95× vs ~285–410× faster than the original, 3 of 3 runs). The tester score was 1.0
in both arms because the mutants were too easy. Round 3 tests these two points
confirmatorily and reports cost next to quality.

## Design

* **Tasks** (`evals/tasks/r3/`, short plain prompts, 11–25 words, no output format):
  * `r3-optimize-1`, `r3-optimize-2`: the round-2 short optimize prompts on the same
    workspaces (where the observation came from: replication).
  * `r3-optimize-3` (`dedupe.py`, transitive duplicate grouping) and `r3-optimize-4`
    (`sessions.py`, per-user session statistics): new, written after round 2. Hidden
    test = exact agreement with the original on fixed and 300–400 random inputs.
  * `r3-tests-3` (`bizdays.py`) and `r3-tests-4` (`versions.py`): new, 12 subtle
    mutants each (boundaries, half-open intervals, ordering rules, inverted flags).
    An oracle suite kills all 24 mutants and passes on the reference, so every
    mutant is killable.
* **Agents:** Claude Code, `claude-sonnet-5-5` (primary) 5 repetitions per task and arm
  (60 runs); `claude-haiku-5-5` (secondary) 3 repetitions (36 runs).
* **Arms, isolation:** unchanged, except the per-run time limit is 1800 s in both arms (round 2: 900 s; skill-arm optimize runs averaged 764 s on Sonnet). No judge is used in this round (all grading is
  programmatic), so blinding does not apply. The blinding pattern was nevertheless
  widened to v3 for future rounds (bare `.claude`/`.agents`, "the skills").
* **Metrics:**
  * optimize: uncapped `log10(speed-up)` against the original (median of 3 timings
    each); an incorrect result or a slow-down counts as 0.
  * tests: mutant kill rate (0 if the suite fails on the reference code).
  * cost: tokens, wall time, and metric per 100k tokens (descriptive).
* **Exclusions:** runs that never started are re-run; timeouts count as results.

## Hypotheses

Effect = mean over tasks of (mean skill − mean control); two-sided permutation test
within task (4000 draws); bootstrap CI within task × arm.

* **H1 (primary):** Sonnet, optimizer, pooled over the 4 optimize tasks: effect on
  log10 speed-up > 0 at α = 0.05.
* **H2 (secondary):** Sonnet, tester, pooled over the 2 new test tasks: effect on kill
  rate > 0 at α = 0.05 (Holm with H1 is reported too).
* **Secondary, descriptive:** H1 on the two new optimize tasks only; Haiku for H1/H2;
  number of tests written; tokens and wall time per arm; metric per 100k tokens.

## What would change the conclusions

* H1 holds → the optimizer is reported as "faster code on Sonnet with short requests,
  at higher cost" and its status changes from experimental to supported for that
  setting. If it holds only on the replication tasks and not on the new ones, it is
  reported as task-specific and the status stays experimental.
* H2 holds → the same for the tester.
* All outcomes are published, including no effect or worse results.
