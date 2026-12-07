# Results: alfa-ultimate on Antigravity (Gemini), with Opus as reference

The test plan is [PREREG_ULTIMATE.md](PREREG_ULTIMATE.md). All runs were made on 2026-12-07 from
commit a18a26c, the merge of that plan. This is an **interim report**: the primary test is
complete, but the Antigravity quota ran out partway through the gap runs, and no imp run
completed.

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
it harms. On the 5 repair tasks where Opus completed, there was also no gap between Gemini
and Opus to close.

## What else ran

Analysis output (`evals/harness/analyze_ultimate.py`, all six graded files of 2026-12-07):

- Secondary test over all tasks with both arms valid: 8 tasks (6 repair, 2 gap). Mean
  control 0.982 → skill 0.991, p = 0.50, **not shown**. Only two gap tasks entered, so this is
  not the planned 20-task test.
- Mean difference per subset: repair +0.000 (6 tasks), gap +0.036 (2 tasks), imp no valid run.
- gap-claims-status was the only task with a difference, and the runs were read by hand. The one
  valid control run and one of the two skill runs failed the same check
  (`test_no_stale_recommendation`), scoring 0.86. The other skill run passed all 7 checks.
  The second control run ended on the quota (HTTP 429) and is invalid. One passing run out of
  three is not evidence of a gain, and the skill was written after seeing this task.
- Implicit checks (`test_implicit_*`) exist only in the imp tasks, and no imp run completed, so
  this signal was not measured.
- The skill was read in 19 of the 19 valid skill-arm runs.
- Tokens (input + output + thinking), mean per valid run: control 81,873 and skill 91,762.
  Cached input is reported separately: 256,361 and 355,672. The runs cover different tasks in
  each arm, so this is not a matched comparison. agy does not document whether its output count
  includes thinking, so thinking may be counted twice.
- Median wall time per run: control 257 s, skill 258 s.
- Gap closure, which the plan asks for when Opus scores higher: over the 7 tasks with an Opus
  run, Opus 1.000, Gemini 0.980, Gemini + skill 0.990, so half of a 0.02 gap closed. The whole
  gap and its closure come from the one gap-claims-status task described above, so this figure
  carries no weight.

## Runs lost to quota

| split | model | valid | quota (HTTP 429) | other agy error |
|---|---|---|---|---|
| repair | Gemini | 24 | 0 | 0 |
| repair | Opus | 5 | 0 | 1 (empty conversation id) |
| gap | Gemini | 9 | 18 | 1 (empty conversation id) |
| gap | Opus | 2 | 5 | 0 |
| imp | Gemini | 0 | 28 | 0 |
| imp | Opus | 0 | 7 | 0 |

The full list of the 60 invalid runs, with the reason for each, is printed by
`analyze_ultimate.py` on these files. At the time, agy reported that the Gemini quota resets in about an hour and the Opus quota in
about 108 hours. The plan says invalid runs are re-run once. That re-run has not been done; it
needs quota, which is the CEO's decision. It can change only the secondary and descriptive
figures. It cannot change the primary verdict, because the primary tasks are all at the ceiling.

## What this means

- With this design, the claim "alfa-ultimate brings Gemini up to Opus level" can be neither
  supported nor rejected. On the tasks built before the skill was written, Gemini and Opus both
  score full marks.
- To measure the skill, tasks are needed where Gemini fails without help, and that were built
  without the skill in view. The repo has no such tasks yet.
- alfa-ultimate stays **experimental, not measured**, and opt-in.
