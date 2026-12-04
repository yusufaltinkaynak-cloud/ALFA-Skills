# Repair pilot protocol — 2026-12-04

Freeze this document, skills, tasks and grader in a commit before scored runs.
This is a descriptive pilot, not a confirmatory test or a general model ranking.

## Question and design

Does installing the relevant new skill help an agent complete a working-code
task, and what does it cost? Six new tasks, two per skill:

| Skill | Tasks |
|---|---|
| debugger | tenant cache and aliasing; outbox acknowledgement and retry |
| integrator | billing units/timezones; opaque pagination and record identity |
| migrator | configuration precedence and copying; atomic SQLite schema upgrade |

Models requested: Claude Sonnet 5.5, Claude Haiku 5.5, Codex gpt-6.2-astra.
One repetition per task/model/arm, 36 planned runs. Two workers maximum,
300 seconds per run, seeded shuffled order (23) within each model batch. No
paid API setup or judge calls. Use existing CLI subscription authentication.
If quota/auth/model access prevents a run, retain and report that failure; do
not replace it with a different model under the same label. No post-result
skill tuning, task changes, retries or selective reporting in this pilot.

Control and skill arms have identical task prompts, source files, tool policy,
model and timeout. Only the skill arm contains the **target skill**, through
the agent's native project skill directory. Discovery is automatic; the user
prompt does not force invocation. The original eight skills are not installed.
Fresh random workspace names outside the repository, user configuration/MCP
disabled as in the existing harness; no shared conversations or agent memory.
Installed system capabilities remain part of each CLI; cross-agent differences
cannot be attributed exclusively to the model weights.

### Preflight amendment (before scored runs)

Sonnet text access and Haiku file read/write succeeded. Codex gpt-6.2-astra
text access succeeded, but its tool smoke test could neither read nor write:
`app runtime provisioning service is unavailable; refusing helper fallback`.
Do not run the twelve Codex scoring attempts against a broken shell. Execute
the remaining 24 Claude runs and report Codex as unavailable, not zero-scoring.
No task outputs were inspected to make this amendment.

## Outcomes fixed before runs

- Primary: proportion of tasks passing **every** hidden check, separately by
  requested model and arm. A timeout is an attempted run, graded on its final
  files after terminating its process tree. No-output infrastructure errors
  are excluded from performance scores and counted separately.
- Secondary: mean fraction of hidden test methods passing, with each task
  weighted equally; input+output tokens and wall seconds per attempted run;
  observed target-skill loading. Token accounting/cache conventions differ
  between CLIs, so within-model arm comparisons are most interpretable.
- USD, where available, is CLI-reported API-equivalent cost, not a billed amount.
- Report per-task results as well as aggregates, errors, missing data, permission
  denials and reported model identifiers. No p-values or bootstrap confidence
  intervals from a single repetition. No supported-status promotion.

The grader copies declared editable files into a fresh directory containing
trusted baseline support files and hidden unittest checks. It does not load
agent tests or conftest.py. A protected contract-file edit fails the task.
Individual subtest failures count once per enclosing test method. Executable
reference solutions must pass all checks; each original fixture must fail at
least one. Tests include an induced schema-change failure for transaction
rollback, not just invalid input rejected before mutation.

Records contain the frozen repository commit, task and skill SHA256 hashes,
requested model, tool/token counters, answer and editable submission text.

## Limits known in advance

The same author creates the skills and tasks; they are not independently held
out. Short requests have detailed contracts in SPEC.md, which may supply much
of the guidance a skill would add. Small Python-only fixtures, two tasks per
skill and one repetition cannot establish general superiority, reliability,
significance or results on a production codebase. Scores check functional
behavior; they do not certify the quality of the diagnostic explanation or all
possible edge cases. Latency includes CLI startup and concurrent machine load.
Filesystem isolation prevents accidental discovery, not a hostile agent from
reading arbitrary files. The tested agents are instructed to remain local.
