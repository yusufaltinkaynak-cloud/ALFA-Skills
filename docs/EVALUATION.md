# ALFA-Skills v0.1.0 — evaluation report

Method: [METHODOLOGY.md](METHODOLOGY.md). Raw and graded records for every run
are in [`results/`](../results/). Skills were frozen at commit `3130581`;
held-out tasks were committed at `a4cc36c`, before any final run.

## Round 3: deliverable quality without score caps (2026-12-04, pre-registered)

Round 2 scores sat at the ceiling, and the optimizer score was capped at a 100×
speed-up. Round 3 measures how good the delivered code is, with no cap, and puts
cost next to it. Plan and hypotheses were committed before any run
([PREREG_ROUND3.md](PREREG_ROUND3.md), commits `165a506` and `b436b15`). Setup:
6 short-prompt tasks, 4 optimize and 2 tests. `r3-optimize-1` and `-2` replicate the
round-2 observation on the same workspaces. `r3-optimize-3`, `-4`, `r3-tests-3` and
`-4` are new, each tests task with 12 subtle mutants. Claude Code ran with a
1800 s limit in both arms: Sonnet 5.5 with 5 repetitions (60 runs) and Haiku 5.5
with 3 (36 runs). There were no infrastructure errors and no timeouts. `skills_sha256` is identical in all 96
runs. v0.2.0, merged later the same day, changed only the `version` field of these
skills, so the measured skill text is the current one. The Haiku records show `b436b15+dirty`: the only uncommitted file was the
Sonnet raw-result file written just before. All grading is programmatic, so no judge was used.
Summary table: [`results/r3-summary.md`](../results/r3-summary.md).

| | Sonnet 5.5 | Haiku 5.5 |
|---|---|---|
| **H1 optimizer, log10 speed-up, 4 tasks** | **+0.226**, 95% CI [+0.163, +0.286], **p = 0.0005**, Holm p = 0.001 (≈ 1.7× faster code) | −0.008, [−0.057, +0.034], p = 0.77 |
| … new tasks only (optimize-3, -4) | +0.059, [−0.004, +0.129], p = 0.12 | +0.017, [−0.044, +0.077], p = 0.72 |
| H2 tester, mutant kill rate, 2 new tasks | +0.000 (1.00 in all 20 runs), Holm p = 1.0 | −0.194, [−0.500, −0.042], p = 0.10 |
| Test functions written, valid suites (control → skill) | 19.8 → 26.4, p = 0.001 | 40.3 (n = 6) → 49.6 (n = 5) |
| Skill loaded in skill-arm runs (optimize / tests) | 20/20 / 10/10 | 6/12 / 0/6 |
| Optimize: tokens / wall time per run (control → skill) | 202k → 242k / 197 s → 497 s | 220k → 293k / 262 s → 409 s |
| Tests: tokens / wall time per run (control → skill) | 173k → 191k / 38 s → 149 s | 352k → 518k / 59 s → 95 s |
| USD per run as reported by the CLI, optimize (control → skill) | 0.110 → 0.158 | 0.008 → 0.011 |

Speed-up of the delivered code per run on Sonnet (× faster than the original):

| Task | Control | Skill |
|---|---|---|
| r3-optimize-1 (replication) | 94, 86, 94, 90, 93 | 280, 277, 281, 283, 343 |
| r3-optimize-2 (replication) | 171, 155, 170, 168, 166 | 176, 437, 149, 535, 512 |
| r3-optimize-3 (new) | 14 616, 15 068, 15 015, 13 780, 14 715 | 18 040, 20 710, 14 987, 15 164, 14 716 |
| r3-optimize-4 (new) | 166, 176, 103, 173, 238 | 163, 206, 164, 179, 263 |

Every delivered optimisation passed the hidden correctness test in both arms on
both models.

**What this means.**
* H1 holds on Sonnet: with the optimizer skill the delivered code was faster,
  about 1.7× on the geometric mean over the 4 tasks. The effect comes almost
  entirely from the two replication tasks, where it is large and consistent
  (optimize-1: about 3× faster in 5 of 5 runs). In the one run read closely (exploratory), the control
  run rewrote the function without timing it. The skill run measured first, found a
  second hot spot (timestamp parsing) and checked identical output on edge cases.
* On the two new tasks the effect is in the same direction but small and not
  significant (+0.059, about 1.15×). From reading the code (exploratory), both arms
  already found the main algorithmic fix there.
* H2 does not hold: even with 12 subtle mutants, Sonnet killed all mutants in all
  20 runs in both arms. The skill made Sonnet write more tests (about +33 %), which
  did not change the kill rate on these tasks.
* Haiku: no optimizer effect. The tester difference (−0.194, not significant) comes
  from three skill-arm runs on `r3-tests-4`, and neither cause is weak testing:
  * **Task-design flaw.** The reference `versions.py` accepts non-ASCII digits
    (`\d` in its pattern) although its docstring says ASCII integers. Every
    `r3-tests-4` run in both arms and on both models pointed this out. One Haiku
    run kept a failing test for it, so its suite fails on the reference and scores 0
    as pre-registered. Two other runs marked the test as an expected failure.
  * **Unspecified behaviour.** Those two runs each missed mutant m10, which changes
    which of two equal versions `latest()` returns. The docstring does not say, and
    one run said it left this untested on purpose.
* The Haiku tester skill was never invoked (0/6 tester runs). Its description is
  still in the agent's context in the skill arm, so an influence cannot be ruled out.
  `skills_used` records only the Skill tool and reads of `skills/alfa-*` files.
* Cost on Sonnet: more tokens (+20 % on optimize, +10 % on tests) and much more wall
  time (2.5× on optimize, 4× on tests). On Haiku: +33 % / +47 % tokens, 1.6× wall time. Quality per 100k tokens was not better with
  the skill on most tasks (see the summary table).

**Status (as pre-registered):** H1 holds pooled over the 4 tasks, but the
pre-specified new-tasks-only comparison is not significant (+0.059, p = 0.12). Under
the rule, the optimizer result is therefore reported as *task-specific*, and `alfa-optimizer`
stays **experimental**. `alfa-tester` stays **experimental**. No status changes in
this round.

## Round 2: short prompts (2026-12-03, pre-registered)

Round 1 (below) gave the agent detailed prompts that already stated scope, rigour
and output format, which is the guidance a skill is meant to supply. Round 2 asks
whether skills help when the user writes a short, plain request instead. The plan,
hypotheses and analysis were committed before any run
([PREREG_SHORT_PROMPTS.md](PREREG_SHORT_PROMPTS.md), commit `784d375`). Setup:
16 short prompts (12–40 words; the two architecture tasks ~150 words of hard facts)
on the same workspaces and hidden graders, Claude Code, 3 repetitions per task and
arm, 192 runs. There were no infrastructure failures. Two Haiku runs timed out and
are scored as they stand. The run records show `repo_commit` `784d375+dirty`: the
only uncommitted files were the excluded smoke-test results (`results/smoke/`), and
`skills_sha256` matches the skills at `784d375`. Summary table: [`results/short-summary.md`](../results/short-summary.md).

| | Sonnet 5.5 | Haiku 5.5 |
|---|---|---|
| **H1/H2 pooled effect, 16 tasks** | **+0.037**, 95% CI [+0.022, +0.054], **p = 0.0035** | +0.018, [−0.013, +0.050], p = 0.36 |
| … without the architect tasks *(exploratory, not pre-registered)* | +0.013, p = 0.23 | +0.023, p = 0.22 |
| H3 short minus long effect | +0.015, [−0.004, +0.034] | +0.027, [−0.016, +0.069] |
| H4 worst run per task (control → skill) | 0.836 → 0.900 | 0.777 → 0.801 |
| H4 runs scoring < 0.5 | 0/48 → 0/48 | 2/48 → 0/48 |
| Within-task SD (control → skill) *(exploratory)* | 0.032 → 0.010 | 0.050 → 0.049 |
| Skill loaded in skill-arm runs | 48/48 | 24/48 |
| Tokens per run (control → skill) | 157k → 217k (+38 %) | 172k → 252k (+46 %) |
| Wall time per run (control → skill) | 48 s → 129 s | 93 s → 99 s |
| USD per run as reported by the CLI (control → skill) | 0.130 → 0.182 | 0.007 → 0.012 |

Per skill (Holm over 8 skills per model): **alfa-architect on Sonnet +0.20,
95% CI [+0.15, +0.26], p = 0.005, Holm p = 0.040**. These are exact values: 2 tasks × 3 repetitions allow only 400 permutations, so the smallest possible p is 0.005. The Monte Carlo output in `results/short-summary.md` shows 0.004 / 0.034. This is the first per-skill result
to survive correction. Without the skill, Sonnet missed the exit path in all 3
runs of one architecture task. On the other, it missed the storage sizing and the
comparison of alternatives in all 3 runs. With the skill only one item in one run
was missed. Every other skill/model pair: |diff| ≤ 0.06 on Sonnet; on Haiku
director +0.13 (p = 0.25), the rest ≤ 0.02. Scientist, tester and (nearly)
optimizer were at the ceiling in both arms even with short prompts.

**What this means.**
* H1 holds: with short requests on Sonnet, the skills raise scores and make runs
  more consistent (lower spread, better worst run). The effect is small on a 0–1
  scale, and most of it comes from the architect skill. Without the two
  architecture tasks the remaining pooled effect is +0.013 and not significant.
* H2 does not hold: on Haiku there is no significant effect. A likely reason is
  that Haiku loaded a skill in only half of the skill-arm runs (memory 0/6,
  scientist 1/6, architect 2/6), so in many runs the skill was present but unused.
* H3 is in the predicted direction on both models but not significant.
* Cost is real: about +40 % tokens, and 2.7× wall time on Sonnet.
* Caveats for the architect result: it rests on 2 tasks. These are the same briefs whose round-1 results suggested the hypothesis, and the checklist items it gains on (alternatives, sizing, exit path) are ones the skill explicitly asks for. A confirmation on new architecture briefs is still the next step.
* Codex: the optional exploratory Codex arm was not run (free quota exhausted; paid credits need approval).
* Known blinding gap: in 2 Haiku director runs (skill arm) the judge text still mentioned the `.claude` folder. This affects only Haiku director (+0.13, not significant); the leak pattern will be widened in a follow-up.

**Status change (as pre-registered):** `alfa-architect` is marked *supported on
Claude Sonnet 5.5 with short requests* (this supersedes the round-1 verdict table below). The other seven stay **experimental**. For
Haiku, the trigger rate rather than the skill content is the first thing to fix.

## Round 1 headline (v0.1.0, detailed prompts)

On 16 held-out tasks (2 per skill, 3 repetitions per arm) with **Claude Sonnet
5.5** and **Claude Haiku 5.5**, **no skill showed an improvement that survives
correction for testing 8 skills per model** (Holm). All eight skills are
therefore marked **experimental** for v0.1.0.

The most promising signal is **alfa-architect**: higher checklist scores on all
three agents (Sonnet +0.09, p = 0.020; Haiku +0.15, p = 0.013; Codex +0.17, p = 0.51
with n = 2 per arm), but not significant after Holm correction
(0.020 × 8 = 0.16). The gain is also **narrow**: it comes mostly from two
checklist items that the skill explicitly asks for (comparing alternatives,
stating an exit path / reversal cost). The likely effect is "the agent reliably
covers these points", not better architecture decisions in general.

The other seven skills showed **no measurable benefit** on these tasks, mainly
because the agent without the skill already scored at or near the maximum
(ceiling effect). Skills increased token use in almost every skill/agent
combination (20 of 22; +12 % to +182 %); the exceptions were optimizer (−6 %)
and security (−1 %) on Haiku. The tester skill roughly quadrupled wall time on
Sonnet.

"Experimental" is a statement about what these tasks could detect, not proof
that the skills are useless.

## Correction notice (blind judging)

An independent audit found that the first grading of the rubric tasks
(architect, memory, director) was **not blind**: run directories contained the
arm label (`…/skill/r3/…`), and some answers quoted that path, named the skill,
or said they had (not) run the skill's bundled checker, so the judge could infer
the arm.

Answers containing such traces (answer plus deliverable file):

| Agent | Skill arm | Control arm |
|---|---|---|
| Sonnet | 5 / 18 | 0 / 18 |
| Haiku | 9 / 18 (2 of them only a skill-template comment) | 5 / 18 (path with `control`) |
| Codex | 2 / 6 | 0 / 6 |

A first fix (replacing words with placeholders) was itself found by a second
independent review to be insufficient: sentences such as "I didn't run the
`<guide>`'s validator" still revealed the arm, and the placeholders appeared
only in skill-arm texts. The current fix (`common.blind`, `BLIND_VERSION = 2`)
**removes every sentence or line** that contains a trace, in both arms alike
(paths, skill folders and names, bundled script names, "the skill's …",
"plan checker/validator", HTML comments from skill templates); only the home
directory is replaced in place. We checked all 84 judged texts by hand-reviewed
pattern search; no remaining arm-revealing sentence was found. New runs use
random directory names. All rubric records of the three final runs were
re-judged (`evals/harness/regrade_blind.py`); every record keeps the original
unblinded score (`grade.unblinded_score`) and the superseded first re-judge
(`grade.blind_history`).

One trace cannot be removed: when the memory skill was used, the decision file
tends to follow the skill's template layout (`## D-001: …`). That is the
skill's actual output, not a leak in the narrow sense, but a judge could
recognise it.

Effect on the numbers: compared with the unblinded grading, 22 of 84 scores
changed (mean absolute change 0.037, largest 0.33). **Most of that is judge
noise, not leak removal**: on the 63 texts that the current blinding does not
alter, repeated judge calls on the same input gave a different score in 5 to 13
of 63 cases depending on which two passes are compared (mean 0.009–0.03,
largest 0.11–0.22).

This matters for architect. Blinding does not change any architect text, yet
across three judge passes on the same answers the architect difference moved
(Sonnet +0.11, +0.11, +0.09; Haiku +0.13, +0.19, +0.15) and its p-value with it
(Haiku 0.016, 0.004, 0.013). The architect p-values therefore depend on the
judge call; this, together with the Holm correction, is why architect is marked
experimental.

## Results — Claude Sonnet 5.5, final split (n = 6 runs per arm per skill)

| Skill | Control | With skill | Diff | 95% CI† | p | Trigger rate* | Tokens ctl→skill | Time s ctl→skill |
|---|---|---|---|---|---|---|---|---|
| alfa-architect | 0.91 | 1.00 | +0.09 | [+0.06, +0.11] | 0.020 | 100% | 47.9k→84.5k | 123→117 |
| alfa-director | 0.87 | 0.94 | +0.07 | [+0.06, +0.11] | 0.10 | 100% | 72.5k→85.0k | 44→61 |
| alfa-optimizer | 0.96 | 1.00 | +0.03 | [−0.01, +0.10] | 1.00 | 100% | 253k→297k | 157→85 |
| alfa-memory | 1.00 | 1.00 | 0.00 | – | 1.00 | 100% | 111k→130k | 27→33 |
| alfa-scientist | 1.00 | 1.00 | 0.00 | – | 1.00 | 83% | 156k→182k | 36→45 |
| alfa-security | 1.00 | 1.00 | 0.00 | – | 1.00 | 50% | 80k→93k | 25→26 |
| alfa-tester | 1.00 | 1.00 | 0.00 | – | 1.00 | 100% | 248k→315k | 85→319 |
| alfa-auditor | 0.96 | 0.94 | −0.02 | [−0.05, +0.01] | 0.52 | 17% | 72k→81k | 22→24 |

Holm-corrected threshold for the smallest of 8 p-values: 0.05 / 8 = 0.006.
No skill reaches it.

† The bootstrap resamples runs **within** each task and arm; it does not
resample tasks. With two tasks per skill the interval describes these two tasks
only and says nothing about new tasks.

\* Trigger rates for Claude are **lower bounds** in both Claude tables: during
these runs a skill file read through a Windows path (`skills\alfa-…`) was not
detected; only the `Skill` tool and forward-slash paths were (fixed afterwards).

### What changed behaviour

- **architect**: the six control runs missed 5 checklist items in total — exit
  path / reversal cost 3 times (all on one brief), alternatives once, storage
  sizing once. The six skill runs missed none. The skill text explicitly asks for
  alternatives and an exit path; the checklist was written by an agent that had
  not seen the skill.
- **director**: on one task the skill removed dependency and same-file conflicts
  that appeared in some control runs; not significant (p = 0.10).
- **auditor / security**: Sonnet found 100% of the seeded defects in every run,
  with or without the skill. The skills were loaded in at least 17% / 50% of
  runs (lower bounds, see above) when the prompt asked for a review in the shape
  "end with this JSON".

## Results — Claude Haiku 5.5, final split (n = 6 runs per arm per skill)

| Skill | Control | With skill | Diff | 95% CI† | p | Trigger rate* | Tokens ctl→skill | Time s ctl→skill |
|---|---|---|---|---|---|---|---|---|
| alfa-architect | 0.81 | 0.96 | +0.15 | [+0.07, +0.20] | 0.013 | 83% | 59.6k→84.3k | 126→89 |
| alfa-security | 0.91 | 0.97 | +0.07 | [+0.03, +0.12] | 0.14 | 100% | 116k→115k | 43→48 |
| alfa-memory | 0.98 | 1.00 | +0.02 | [+0.00, +0.06] | 1.00 | 100% | 134k→257k | 37→57 |
| alfa-tester | 1.00 | 1.00 | 0.00 | – | 1.00 | 0% | 397k→466k | 113→128 |
| alfa-optimizer | 1.00 | 0.99 | −0.00 | [−0.01, −0.00] | 0.19 | 100% | 303k→285k | 272→373 |
| alfa-auditor | 0.95 | 0.91 | −0.03 | [−0.06, +0.00] | 0.35 | 100% | 84k→237k | 27→46 |
| alfa-director | 0.91 | 0.87 | −0.04 | [−0.11, +0.02] | 0.80 | 50% | 87.6k→130k | 60→77 |
| alfa-scientist | 1.00 | 0.77 | **−0.23** | [−0.35, +0.00] | 0.41 | 17% | 305k→341k | 69→76 |

- **architect**: control runs missed 10 items (exit path / reversal cost 6,
  alternatives 2, storage sizing 2); skill runs missed 2 (alternatives 1, exit
  path 1). Same direction and same narrow pattern as on Sonnet.
- **scientist**: on the task whose ground truth is *supported* (an effect that
  survives stratification), two of three skill-arm runs answered
  *inconclusive*. **We cannot attribute this to the skill**: in both of those
  runs the skill was not detected as loaded (`skills_used` empty; detection was
  incomplete, see the trigger note). It is not significant (p = 0.41). We keep
  it as a risk to re-test, not as a finding.
- **security** shows a positive but non-significant trend (+0.07).
- **optimizer** used slightly fewer tokens with the skill on Haiku.

## Results — OpenAI Codex (model `gpt-6-astra`), final split, 1 repetition

Limited by the ChatGPT plan's usage quota: one repetition per arm was planned
(n = 2 runs per arm per skill), and 10 of 32 runs were lost to the quota
(excluded, not scored). Scientist and tester could not be measured. Treat these
numbers as a direction check only; none is statistically significant.

| Skill | n (ctl/skill) | Control | With skill | Diff | Trigger rate‡ | Tokens ctl→skill | Time s ctl→skill |
|---|---|---|---|---|---|---|---|
| alfa-architect | 2/2 | 0.83 | 1.00 | +0.17 | 100% | 77.8k→87.7k | 162→196 |
| alfa-director | 2/2 | 1.00 | 1.00 | 0.00 | 100% | 43.6k→97.2k | 83→108 |
| alfa-memory | 2/2 | 1.00 | 1.00 | 0.00 | 100% | 90.8k→130k | 62→132 |
| alfa-optimizer | 2/1 | 0.99 | 0.99 | 0.00 | 100% | 326k→736k | 213→290 |
| alfa-auditor | 2/2 | 0.80 | 0.78 | −0.02 | 100% | 92.1k→130k | 59→80 |
| alfa-security | 2/1 | 0.96 | 0.86 | −0.14 | 100% | 70.2k→131k | 51→93 |

‡ For Codex, "triggered" means the skill's path appeared in the event log
(substring match); this shows the skill file was opened, not how much of it was
followed.

The architect difference points the same way on an agent from another vendor
(control missed exit path and alternatives, as on Claude). Codex opened the
installed skill in every measured run, so the same skill folders work in both
agents.

## Verdict per skill (v0.1.0)

| Skill | Status | Evidence |
|---|---|---|
| alfa-architect | experimental, **most promising** | + on all three agents; p = 0.020 / 0.013 on Claude, not significant after Holm; narrow (alternatives, exit path) |
| alfa-director | experimental | + on Sonnet (p = 0.10), none elsewhere |
| alfa-memory | experimental | ceiling after blind re-judging |
| alfa-security | experimental | + trend on Haiku, − on one Codex run |
| alfa-optimizer | experimental | ceiling everywhere; more tokens on Sonnet and Codex |
| alfa-tester | experimental | ceiling everywhere; up to 4× wall time |
| alfa-auditor | experimental | ceiling; slight − on all three agents |
| alfa-scientist | experimental, **re-test** | ceiling on Sonnet; unexplained − on Haiku (skill not detected as loaded) |

Next steps: a pre-registered confirmatory test of the architect hypothesis
alone (one test, no multiplicity correction needed) on new briefs; harder
held-out tasks (larger codebases, subtler defects) so that the skills have room
to help; more tasks per skill so that results can generalise; several judge
calls per answer or a second judge from another model family; a cheaper "lite"
variant of the token-heavy skills; a re-test of scientist with complete trigger
detection.

## Development rounds (not used for claims)

- Round 1 (Sonnet): ceiling on all tasks; auditor, security and optimizer were
  never triggered. Descriptions were rewritten to state when to use the skill.
- Round 1 harness bug: the tool allow-list blocked `cd skill && python script`,
  which only affected the skill arm; the allow-list was widened for both arms.
- Round 2 (Sonnet, Haiku, Codex): trigger rate 100% for all skills on Sonnet
  and Codex; scores still at ceiling. A Sonnet re-run replaced a batch lost to a
  usage limit; failed runs with no model output are excluded, timeouts are not.
- Dev-round rubric scores were graded before the blinding fix and were not
  re-judged; they are not used for any claim.

## Threats to validity

See [METHODOLOGY.md](METHODOLOGY.md#known-limitations). In particular:

- Few tasks per skill (2); the statistics do not generalise beyond these tasks.
- Rubric scoring uses one call of one language-model judge (Sonnet, which also
  produced one of the evaluated arms).
- The blinding procedure was revised twice after the results were first seen.
  Each revision was triggered by an audit finding about leakage, not by the
  scores, and every intermediate score is kept in the records; still, readers
  should treat the architect p-values as exploratory.
- The task author and the skill author share a model family.
- Both arms of a task ran concurrently with other runs, so wall times are
  affected by machine load and are indicative only.
- The final runs predate per-run provenance; their skill version is identified
  by the frozen commit above. New runs record `repo_commit` and `skills_sha256`.
- Cost in USD is the CLI's API-equivalent estimate, not an amount billed (runs
  used a subscription).
