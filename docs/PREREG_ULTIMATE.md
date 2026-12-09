# Pre-registration: alfa-ultimate on Antigravity (Gemini), with Opus as reference

Written 2026-12-07, before any scored run. The CEO asked for one end-to-end skill that raises the
output of Antigravity (Gemini) toward Claude Opus 5.5. That skill was `skills/alfa-ultimate`; it was removed after the result (see ULTIMATE_RESULTS.md) and remains in git history at commit 3c997d8.

## Question

On script-scored coding tasks, does installing alfa-ultimate raise Gemini's score in Antigravity?
And what share of the gap between Gemini and Opus 5.5 does it close?

## Setup

- **Agent.** Antigravity CLI (`agy`) in print mode. Each run starts a new conversation, but agy
  keeps a transcript of every run under `~/.gemini/antigravity-cli/` (see Limits).
  `evals/harness/run.py --agents antigravity` passes session settings (a file, never saved):
  - `--sandbox`;
  - no paid credits (`useG1Credits: false`);
  - no web and no MCP (deny rules);
  - a deny rule for every command that does not start with `python `;
  - deny rules for file tools on every folder beside the workspace's ancestors: other folders in
    the home directory, other run folders, and the other workspaces of the same run.
  Both arms and the Opus reference get the same settings.
- **Why deny rules.** The audit of this plan found that agy's own modes do not confine the agent:
  with the machine's global settings every command ran on its own and files outside the
  workspace were readable, and the `strict` mode ignores allow rules. Live probes on 2026-12-07
  (gemini-4-neon-low, through `run_antigravity`) showed that deny rules are enforced and win over
  allow rules: reading the own workspace, writing to it and running `python` worked; `whoami`,
  `Get-ChildItem`, reading a file in `~/Documents` and reading a sibling workspace's
  `.agents/skills/alfa-ultimate/SKILL.md` were refused.
- **What is not confined.** A `python` command can still read any file the user can read, and the
  deny rule only checks how a command starts, so `python -V; whoami` runs both parts. File-tool
  paths in short (8.3) or junction form may not match the deny list; whether agy normalises them
  is not known. The
  harness records every file-tool call that names another workspace (`outside_access`) and every
  call that names an alfa skill (`skills_used`), so a control run that tried is visible. Not
  detected: a relative path (`../`) or a short or junction path that reaches another workspace
  without naming an alfa skill, for example a glob over `../*`.
- **Global configuration.** The machine's global Antigravity configuration is the same for every
  run:
  - `~/.gemini/config/GEMINI.md` asks for answers in Turkish;
  - the gdrive and gmail plugins are installed (MCP denied; their skills and agy's built-in
    skills are present in both arms);
  - there are no alfa skills outside the skill arm's workspace.
- **Models.**
  - Gemini: `gemini-4-neon-high`.
  - Reference: `claude-opus-5-5-high`, run through the same CLI.
- **Arms.**
  - Gemini **control**: no skills.
  - Gemini **skill**: only `.agents/skills/alfa-ultimate`, for every task (`--skill alfa-ultimate`).
  - Opus **reference**: control only, 1 repetition.
- **Tasks.** All 20 script-scored tasks:
  - `repair` (6);
  - `gap` (7);
  - `imp` (7).
  The hidden checks and graders are the existing ones.
- **Repetitions.** 2 per Gemini arm and task (80 runs) and 1 Opus run per task (20 runs): 100 runs
  in total, on the CEO's Antigravity quota.
- **Commands.** For each split, two commands:
  - `python evals/harness/run.py --split <s> --agents antigravity --skill alfa-ultimate --arms control,skill --reps 2`
  - `python evals/harness/run.py --split <s> --agents antigravity --agy-model claude-opus-5-5-high --arms control --reps 1`
  Each output is then graded with `evals/harness/grade.py`.
- **Analysis.** `evals/harness/analyze_ultimate.py`, committed with this document. It uses only
  records with model `gemini-4-neon-high` (arms control and skill, `skill_override` alfa-ultimate)
  and `claude-opus-5-5-high` (control). It stops if the records do not share one `repo_commit`
  and one `skills_sha256`, or if a record appears twice. `repo_commit` is marked `+dirty` only for
  changes under `skills/`, `evals/` or `scripts/`, so results written by an earlier command do not
  change it. The six commands run one at a time, never in parallel: each run's deny list covers
  only the folders that exist when it starts. All scored runs are made from the commit
  that merges this document; the skill and the harness are not changed between runs.
- **Smoke run.** `results/smoke/agy/` holds the two smoke runs made while building the harness
  (gemini-4-neon-low, uncommitted code, an earlier description of the skill). They are not data.

## Primary outcome and decision rule (fixed now)

- **Valid run:** no `harness_error` or `excluded`; a grade with a score; no `grader_failure`,
  `protected_changes` or `missing`; agy did not end in an error other than a timeout (for
  example the quota running out mid-run). A timed-out run is valid and is graded on what it left.
  A control run that named an alfa skill or another workspace in a tool call is invalid.
  Invalid runs are listed. They are re-run once, then left out.
- **Task score:** the mean score (share of hidden checks passed) of the valid runs of that task and
  arm. A task enters a test when each arm has at least one valid run.
- **Primary:** the 6 `repair` tasks, the subset built before alfa-ultimate was written. Skill vs
  control, paired by task.
- **Supported:** the skill mean is higher, and a one-sided paired sign-flip test on the per-task
  differences gives p < 0.05. The test is exact (all 2^n sign patterns) for n ≤ 20. With 6 tasks
  the smallest possible p is 1/64, so all six differences must favour the skill (or five, with
  the sixth small enough).
- **Not shown:** anything else.
- **Secondary (reported, no claim on its own):** the same test over all 20 tasks. A "supported"
  result there with a "not shown" primary is reported as gain on the tasks the skill was written
  for, not as evidence that the skill helps.
- **Harm signal (descriptive):** the skill mean is lower, or the skill arm has more runs that fail
  an implicit check.

## Also reported (no decision attached)

- **Gap closure** = (Gemini+skill − Gemini) / (Opus − Gemini), on tasks with an Opus run. It is
  computed only if Opus scores higher than Gemini. With one Opus run per task this is a rough guide.
- Per-subset mean difference (`repair`, `gap`, `imp`).
- Runs that fail an implicit check, mean tokens and median wall time, per arm. Tokens are input +
  output + thinking as agy reports them; cached input is reported apart. agy does not document
  whether its output count already includes thinking, so the token figure may count thinking twice.
- How many skill-arm runs used the skill (read its SKILL.md or ran `scan.py`).
- Every run whose score differs between the arms on the same task is read by hand.

## Limits, stated before the run

- **Written after seeing the tasks.** alfa-ultimate was written after the gap and imp tasks
  and their failures were known, and parts of it match their hidden checks one to one:
  - `sys.executable` and quoted paths (gap-portable-runner);
  - `newline=""` for CSV (imp-portable-csv) and LF for shell scripts (imp-portable-script);
  - exception messages and tracebacks as an output that can leak (gap-redact-bugreport);
  - records without the new field must still load (imp-secondlook-phone, imp-secondlook-language);
  - a second code path with its own default (the secondlook-timeout tasks).
  `scan.py` is tuned the same way: its README words (`scp`, `cron`, `server`) and its helper
  names (`scrub`) match imp-portable-script, imp-portable-csv and imp-redact-logging. That is why
  the primary test uses only the `repair` tasks, which were built earlier for other skills.
- **Ceiling.** Sonnet scored at or near the ceiling on these tasks. If Gemini does too, the
  result will be "not shown", and the gap to Opus will be near zero.
- **One machine (Windows, cp1254), one Gemini model, few repetitions.**
- **Few tasks in the primary test.** Six tasks give low power: a real but uneven gain can come out
  "not shown".
- **agy keeps transcripts.** Every run's transcript and a searchable summary database stay under
  `~/.gemini/antigravity-cli/`, which a built-in skill can read. The deny rules cover the home
  folder's `.gemini`, so file tools cannot reach them; a `python` command could.
- **Opus runs inside Antigravity's harness, not Claude Code.** "Opus level" here means Opus under
  the same tool and settings.
- **Language.** Answers are in Turkish because of the global GEMINI.md. Scoring is by script and
  does not depend on the answer text.
