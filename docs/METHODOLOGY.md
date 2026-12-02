# Evaluation methodology

Question: **does installing an ALFA skill make an agent do the job better, at
what cost?** Each skill is tested on tasks of the kind it is meant for.

## Design

- **Arms.** *control*: a clean workspace with only the task files.
  *skill*: the identical workspace plus all eight ALFA skills in the agent's
  project skill folder (`.claude/skills/` or `.agents/skills/`). Installing all
  eight (not only the relevant one) mirrors real use and also tests whether the
  agent picks the right skill.
- **Equal conditions.** Same prompt (it never mentions skills), same model and
  version, same tool allow-list, same time limit, no MCP servers, user-level
  settings and plugins disabled (`--setting-sources project`), no session
  persistence. Built-in skills of the agent are present in both arms.
- **Isolation.** Every run gets a fresh directory **outside** the repository
  (default `~/.alfa-skills-evals/`), so the control arm cannot discover the
  skills by walking up the directory tree.
- **Natural triggering.** Skills are not invoked by name. We record whether the
  agent actually loaded an ALFA skill (trigger rate). A skill that is never
  loaded cannot help; that is part of the result.
- **Splits.** `dev` tasks (one per skill) are used while improving skills.
  `final` tasks (two per skill) were written by a separate agent that was
  instructed not to read the skills, and are committed before any final run.
  Skills are not changed after final runs start.
- **Repetitions.** 2 per task and arm on dev, at least 3 on final.

## Grading (blind)

Graders receive only the answer text and the workspace, never the arm or agent
label, and process runs in random order.

| Task type | Skills | Score (0–1) |
|-----------|--------|-------------|
| findings | auditor, security | F1 of reported findings vs seeded defects, matched by file and line (±2 lines, nearest-first, one-to-one) |
| tests | tester | share of hidden realistic mutants killed by the agent's tests; 0 if the tests fail on the correct code |
| optimize | optimizer | 0 if hidden correctness tests fail; else log10(speed-up)/log10(100), capped at 1 |
| verdict | scientist | 0.7 × correct verdict + 0.3 × key confounder named |
| rubric | architect, memory, director | share of binary checklist items a separate judge model marks satisfied, given an anonymised response |

## Statistics

Per skill and agent: mean score per arm; difference = mean over tasks of
(skill − control); 95% bootstrap CI (runs resampled within task and arm);
two-sided permutation p-value (arm labels shuffled within task). With few
tasks and repetitions these intervals are wide; we report them as they are and
do not claim significance we do not have.

Costs: input + output tokens and USD as reported by the CLI, wall time.

## Known limitations

- The same team wrote the skills and the dev tasks; final tasks were written
  blind to the skills by a separate agent, but by the same underlying model family.
- Line-based matching can miss a correct finding reported at a distant line, and
  counts genuine but unseeded bugs as false positives.
- The rubric judge is a language model, called once per answer; it can be wrong
  and re-judging the same answer can change the score. Its input is blinded with
  `common.blind` (every sentence that mentions a run path, a skill, a bundled
  script or the skill's checker is removed, in both arms) and its
  per-item decisions are stored with the graded results for audit.
- Small numbers of tasks: results describe these tasks, not all possible uses.
