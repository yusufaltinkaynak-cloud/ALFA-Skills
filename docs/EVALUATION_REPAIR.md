# New skills: repair pilot

`alfa-debugger`, `alfa-integrator` and `alfa-migrator` are **experimental**.
Protocol: [PREREG_REPAIR_PILOT.md](PREREG_REPAIR_PILOT.md).

## Outcome

Both models passed every hidden check on every task, in both arms. This pilot
found **no functional-success improvement** from making the new skills available.
It does not show that the skills are useless: these small, specified tasks were
already solved perfectly without them. All three skills remain experimental.

| Model | No skill: fully passing tasks | Target skill available: fully passing tasks | Observed skill loading | Mean tokens, no skill → available | Mean seconds, no skill → available |
|---|---|---|---|---|---|
| Claude Sonnet 5.5 | 6/6 | 6/6 | 6/6 | 101,009 → 111,482 | 31.8 → 32.7 |
| Claude Haiku 5.5 | 6/6 | 6/6 | 0/6 | 162,268 → 138,224 | 55.6 → 31.2 |
| Codex gpt-6.2-astra | not run | not run | unavailable | — | — |

There were 24 scored runs, one repetition per task/model/arm; 44 hidden test
methods across the six tasks, all passed in each of the four model/arm groups.
No scored run timed out, reported a model error, or had a permission denial.
Claude's reported model identifiers matched the requested models.

- **Sonnet:** the target skill was loaded in all six skill-arm runs. Functional
  scores were unchanged; mean reported token use rose **10.4%**. The 3.1% wall
  time difference is descriptive, not evidence of a repeatable latency effect.
- **Haiku:** none of the six skill-arm runs recorded a skill invocation/read.
  The lower token/time averages must **not** be attributed to following the
  skill. The control configuration-migration run alone took 179.6 seconds,
  compared with 42.4 seconds in the skill-available arm. One repetition cannot
  separate run variability from an effect of discovery metadata or other causes.
  Median latency actually rose from 21.1 to 25.4 seconds; the apparent mean
  speed advantage is dominated by that one long control run.
- **Codex:** text preflight succeeded, but the file-tool smoke test failed with
  `app runtime provisioning service is unavailable; refusing helper fallback`.
  This is an execution-environment limitation, not a zero model score. The
  twelve originally proposed Codex runs were omitted before scored experiments.

Tokens include cache-read and cache-creation input reported by the CLI. Do not
interpret the totals as uncached billed tokens. CLI USD values in raw data are
API-equivalent estimates; these runs used existing subscription authentication.

## Reproducibility and scope

Frozen source/protocol commit: `520ae00211627a8420595756f2e93a5d1ea101be`.
Skill fingerprint in every run:
`4c07abba8a9afeda55545703a6fb339150e549604eed30c8bba1c91cd996dd7d`.
Task fingerprints match between arms and models. The Haiku records say
`520ae00…+dirty` because results and report work existed locally; the scored
skills, task fixtures, runner and grader remained unchanged throughout the runs.

Windows, Python 3.12.10, Claude Code 2.1.333; Codex preflight used CLI 0.172.0.
Each model batch used at most two concurrent workers, a 300-second limit and
seed-23 shuffled job order. Only the target skill was installed; discovery was
automatic. Workspaces were outside the repository. No model judge was used.
Reference solutions passed all checks and original defective fixtures failed
before model runs. A deliberate mid-schema-change failure checks rollback.

This is **not an independent held-out benchmark**: the same author prepared the
skills and tasks. The short user requests point to detailed SPEC.md contracts,
which can remove the need for extra skill guidance. Two small Python tasks per
skill and one repetition cannot support significance claims or a general model
ranking. Checks evaluate behavior, not the quality of the diagnostic narrative.
Haiku needs a separate invocation test before judging its use of these skills;
new, larger, independently authored tasks are needed to measure added value.

## Evidence

- [Generated per-task and execution summary](../results/repair-summary.md)
- [Sonnet raw records and submissions](../results/raw/repair/20261204-100218-78db.jsonl)
- [Sonnet deterministic grades](../results/graded/repair/20261204-100218-78db.jsonl)
- [Haiku raw records and submissions](../results/raw/repair/20261204-100549-e6c7.jsonl)
- [Haiku deterministic grades](../results/graded/repair/20261204-100549-e6c7.jsonl)
- [Rerun and replay instructions](../evals/README.md)
