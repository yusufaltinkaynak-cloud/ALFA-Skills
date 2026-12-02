# ALFA-Skills v0.1.0 — evaluation report

Method: [METHODOLOGY.md](METHODOLOGY.md). Raw and graded records for every run
are in [`results/`](../results/). Skills were frozen at commit `3130581`;
held-out tasks were committed at `a4cc36c`, before any final run.

## Headline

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
