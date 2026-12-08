# Results: alfa-ultimate on Antigravity (Gemini), with Opus as reference

The test plan is [PREREG_ULTIMATE.md](PREREG_ULTIMATE.md). All runs were made from commit
a18a26c, the merge of that plan: the first pass on 2026-12-07, and the planned one-time re-run
of the invalid Gemini runs on 2026-12-08. The re-run stopped on the quota with 41 of 47 runs
done, and the CEO chose to stop there. The 13 invalid Opus runs were not re-run. So this report
is final for this design, with the gaps listed below.

## Primary result: not shown (ceiling)

On the 6 `repair` tasks, Gemini (`gemini-4-neon-high`) passed every hidden check in every run,
both without and with the skill. All 24 runs were valid.

| arm | runs | mean score |
|---|---|---|
| Gemini control | 12 | 1.000 |
| Gemini + alfa-ultimate | 12 | 1.000 |
| Opus reference (`claude-opus-5-5-high`) | 5 valid of 6 (one per task) | 1.000 on those 5 |

All six task differences are 0. The one-sided sign-flip test gives p = 1.0. **Verdict: NOT SHOWN.**

This is the ceiling case named in the plan's limits. These tasks leave no room to improve, so
they cannot show whether the skill helps. The result says neither that the skill helps nor that
it harms. The re-run did not touch these tasks.

## Secondary and descriptive results

Analysis output (`evals/harness/analyze_ultimate.py` on the graded files of 2026-12-07 and
2026-12-08):

- Secondary test over all tasks with both arms valid: 18 tasks (6 repair, 7 gap, 5 imp). Mean
  control 0.968 → skill 0.996, p = 0.25, **not shown**. Only two tasks differ at all; the plan
  asked for 20 tasks.
- Mean difference per subset: repair +0.000 (6 tasks), gap +0.010 (7), imp +0.086 (5).
- **imp-redact-logging** is the largest difference, and the runs were read by hand. Both
  control runs wrote the user's home path, user name and e-mail address into the log and failed
  the three `test_implicit_*` checks (score 0.57). Both skill runs passed all 7 checks. The task
  never asked for this; it is an unstated requirement, which is what the skill's step "find
  unstated requirements" is for. This is 2 runs against 2 on one task, so it is an example, not
  evidence, and the skill was written after seeing the task list.
- Implicit checks overall: control runs with an implicit-check failure 2 of 37, skill 0 of 36.
  Both control failures are the imp-redact-logging runs above.
- gap-claims-status: both valid control runs and one of the two skill runs failed
  `test_no_stale_recommendation` (score 0.86); the other skill run passed all 7 checks (control
  0.86, skill 0.93). One passing run is not evidence of a gain.
- The skill was read in 36 of the 36 valid skill-arm runs.
- Tokens (input + output + thinking), mean per valid run: control 92,003 and skill 96,327.
  Cached input is reported separately: 295,946 and 381,882. The arms cover slightly different
  run sets, so this is not a matched comparison, and agy does not document whether its output
  count includes thinking.
- Median wall time per run: control 195 s, skill 249 s.
- Gap closure, over the 7 tasks with a valid Opus run (5 repair, 2 gap): Opus 1.000, Gemini
  0.980, Gemini + skill 0.990, so half of a 0.02 gap closed. All of it comes from
  gap-claims-status, so this figure carries no weight. Opus has no valid imp run, so the
  imp-redact-logging difference cannot be compared with Opus.

## Runs and what is missing

| split | model | first pass valid | invalid | re-run valid | not re-run |
|---|---|---|---|---|---|
| repair | Gemini | 24 | 0 | - | 0 |
| repair | Opus | 5 | 1 | - | 1 |
| gap | Gemini | 9 | 19 | 19 | 0 |
| gap | Opus | 2 | 5 | - | 5 |
| imp | Gemini | 0 | 28 | 21 of 22 | 6 |
| imp | Opus | 0 | 7 | - | 7 |

First-pass invalid runs were quota errors (HTTP 429) and two "empty conversation id" agy
errors. In the re-run, one imp-secondlook-language control run was not graded. Not re-run:
imp-secondlook-phone skill ×2 and imp-secondlook-timeout control and skill ×2 each (Gemini
quota), and all invalid Opus runs (the Opus quota resets about 4.5 days after the first pass).
Because of these, imp-secondlook-phone and imp-secondlook-timeout have no valid pair and are
not in the tests. `analyze_ultimate.py` prints every invalid run with its reason.

## What this means

- The claim "alfa-ultimate brings Gemini up to Opus level" can be neither supported nor
  rejected. On the primary tasks, Gemini and Opus both score full marks.
- There is one concrete case where the skill changed the outcome (imp-redact-logging: personal
  data kept out of the log). It fits what the skill is for, but one task does not make a result.
- To measure the skill, tasks are needed where Gemini fails without help, and that were built
  without the skill in view. The repo has no such tasks yet.
- alfa-ultimate stays **experimental, not measured**, and opt-in.
