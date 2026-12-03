# Pre-registration: short-prompt evaluation (round 2)

Written 2026-12-03, committed before any run of the `short` split. Skills are frozen
at the commit that adds this file; their sha256 is recorded in every run record.

## Why a second round

In round 1 (`docs/EVALUATION.md`) every task prompt spelled out the job in detail:
scope, what to leave out, how rigorous to be, and an exact output format. That is
exactly the guidance a skill is meant to supply, so the control arm already had it
and most tasks were at the ceiling. Round 1 therefore measured "does a skill help when
the user writes a detailed brief". It did not measure the main reason to install a
skill: getting the expected standard **without** writing that brief every time.

## Design

* **Tasks:** `evals/tasks/short/`, one per final task (16). Each reuses the final
  task's workspace and hidden grading material (`"base"` in `task.json`) and replaces
  only the prompt with a short, plain request (12–40 words; the two architecture
  tasks keep their hard facts in ~150 words because no skill can know them). Short
  prompts give no scope, no exclusions, no method and no output format, and never
  mention skills.
* **Arms, isolation, blinding:** unchanged from round 1 (same harness, identical
  prompt in both arms, skills present only in the skill arm's project skill directory,
  arm-neutral workspaces, blind v2 for every text a judge sees).
* **Agents:** Claude Code with `claude-sonnet-5-5` (primary) and `claude-haiku-5-5`
  (secondary), 3 repetitions per task and arm (16 × 2 × 3 = 96 runs per model).
  Codex: 1 repetition, exploratory, only if the free quota allows; no hypothesis test.
* **Grading** (`evals/harness/grade.py`, free-form mode when a task has `"base"`):
  * `findings`: a blinded judge (`claude-sonnet-5-5`) lists the distinct defects the
    answer claims (items the answer itself labels purely stylistic/optional are not
    counted) and marks which seeded defects it identifies. Score = F1.
  * `verdict`: a blinded judge extracts the answer's conclusion
    (supported / not_supported / inconclusive / none), main reason and effect; the
    round-1 rule then scores it (0.7 verdict + 0.3 key factor).
  * `tests`: mutation kill rate as in round 1; test files are taken from `tests/` or,
    if none are there, from any `test_*.py` / `*_test.py` the agent wrote.
  * `optimize`: unchanged (hidden correctness test, then log speed-up).
  * `rubric`: unchanged checklist judge; it sees the final message plus every file the
    agent created or changed (short prompts name no output file).
  * The judge sees the short prompt that was actually given.
* **Smoke test:** before the full run, one repetition of two tasks may be run to check
  the harness. Those runs are excluded from all analyses and reported as such.
* **Exclusions:** runs that never started (usage limit, auth) are excluded and re-run;
  timeouts and wrong answers are results. Nothing else is re-run.

## Hypotheses and analysis

Effect = mean over tasks of (mean skill-arm score − mean control-arm score) per task.
p-values: permutation test, arm labels shuffled within task, two-sided, 4000 draws.
CIs: bootstrap within task × arm.

* **H1 (primary, confirmatory):** on Sonnet, pooled over all 16 short tasks, the
  effect is > 0 at α = 0.05.
* **H2 (secondary):** the same on Haiku.
* **H3 (secondary):** the effect is larger with short prompts than with the detailed
  prompts of round 1 (same model, same tasks): difference of effects with a bootstrap
  CI. Descriptive; the two rounds ran on different days.
* **H4 (secondary, consistency):** with skills, fewer weak runs (score < 0.5), and a
  higher worst run per task (minimum over the 3 repetitions), pooled over tasks.
* **Per skill:** effect, CI and p per skill and model, Holm-corrected over the 8 skills
  per model. Reported for every skill, significant or not.
* **Costs:** tokens, USD as reported by the CLI, wall time, per arm.

## What would change the conclusions

* H1 holds → the README says skills help when the request is short, with the measured
  size; skill status changes only for skills that pass Holm in the per-skill test.
* H1 fails → reported as is; the "experimental" label stays for all eight.
* Any result is published, including a negative or harmful effect.
