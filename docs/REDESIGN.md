# Redesign plan: skills that close observed gaps (2026-12-06)

## Why change

- **What was measured.** Rounds 1–3 measured 14 skills. Two showed a benefit:
  - alfa-architect, for quality on short requests;
  - the plain-notes text, for tokens.
- **The rest.** The other skills mostly added procedure to work the model already did
  well, so they cost tokens without a measured gain.
- **This plan.** It rebuilds the set around the gaps in [WEAKNESSES.md](WEAKNESSES.md).

## Design rules

1. **One skill, one observed gap.** A skill names the weakness it closes and the incidents
   behind it.
2. **A short rule plus a check, not a procedure.** At most about 25 lines of instructions.
   Where a gap is mechanical, a standard-library script checks for it, so the model does not
   have to remember to.
3. **Narrow triggers.** A skill triggers at the moment the gap appears: before a commit,
   after writing a claim, when touching files or paths. It does not trigger on every task.
4. **Fewer skills installed.** Skills without a measured or catalogued gap stay in the
   repository as opt-in.

## New and revised skills

| Skill | Gap | Rule | Check (script) |
|---|---|---|---|
| `alfa-portable` (new) | W1 platform and encoding | Code that reads files, runs processes or prints paths must work on Windows and macOS/Linux, with any encoding and line ending | `portcheck.py`: flags file I/O without an explicit encoding, `subprocess` text mode without an encoding, hard-coded `python`/`python3`, and newline handling that drops CRLF |
| `alfa-claims` (new) | W2 claims beyond evidence | Every number, status and cause in a report, README or PR must point to its source. A cause that was not measured is called a candidate | `claimcheck.py`: lists sentences with causal or absolute wording ("because", "proves", "only", "always", "supported", "significant") that carry no number, link or source nearby, for the agent to verify or soften |
| `alfa-redact` (new) | W3 personal data in outputs | Scan what will be committed or published for home paths, user names and e-mail addresses, in every path form, before commit | `leakscan.py`: Windows, Git Bash, WSL and POSIX home paths (also truncated or escaped), e-mail addresses, and extra names given on the command line |
| `alfa-second-look` (replaces auditor as default) | W4–W6, and defects in general | When work is done, have an independent agent review it with three standing questions: (1) What if an older version or existing state is present? (2) Does the consumer actually read or run what was written? (3) Does it collide with an existing rule or trigger? Every finding must be reproduced | None: it is a brief template for the reviewer |
| `alfa-tester` (revised) | W7 tests that follow the code | Derive cases from the requirement. Pin against fixed expected values, not against a source that can change with the code. Assert return codes. Measure strength by mutation | `mutate.py` (existing) |
| `alfa-architect` (unchanged) | Single-option answers to short requests | As measured | As measured |
| `alfa-plain-notes` (unchanged) | Re-exploring the project every session | As measured | – |

**Default set rule.** A skill is installed by default if it showed a measured benefit
(architect, the plain-notes text) or targets a catalogued gap (the three new skills: portable, claims, second-look). Those that
target a gap are not measured yet. (Updated in 0.3.0: tester moved to opt-in; redact, map and
notes were removed.)

**Opt-in, not installed by default:**
- scientist, memory, director, integrator, migrator, debugger and security, because none
  showed a measured benefit (README.md, rounds 1–3);
- optimizer, whose round-3 benefit came from the tasks that raised the question and did not
  hold on new tasks (README.md, round 3);
- tester, which made agents write more tests but not catch more bugs, and ran 2.5–4 times
  longer (README.md, round 3).

Removed in 0.3.0: map and notes, because both cost more tokens than plain notes
(docs/EVALUATION_MAP2.md, docs/EVALUATION_NOTES.md); redact, which showed no benefit
(docs/IMPLICIT_MAIN_RESULTS.md).

All of them stay in the repository with their current status.

## How to measure it (to be pre-registered before any scored run)

The earlier rounds failed partly because the baseline already scored at the ceiling: in round 3
all mutants were caught in both arms, and in the repair pilot every run passed every hidden check
(README.md, round 3; docs/EVALUATION_REPAIR.md). This
time tasks are chosen where the baseline fails.

1. **Task harvest (pilot, scored by script).** Write two or three candidate tasks per gap,
   each seeded with that gap. Examples:
   - a file reader that is fine on POSIX but breaks on CRLF or cp1252 input;
   - a results summary whose data do not support a "supported" label;
   - a record writer that leaks a truncated home path;
   - an installer re-run over an older install.

   Run Sonnet without skills twice per task. Keep only tasks the baseline fails at least once.
2. **Main run.** For the kept tasks, compare the skill installed vs not installed. Use 5
   repetitions and hidden checks, the same model, and blind scoring. Outcomes:
   - the gap closed (pass rate);
   - tokens;
   - for `alfa-second-look`, defects found per run.
3. **Quota.** About 20–30 runs for the pilot and about 100 for the main run, on the CEO's
   subscription. Runs stop at a usage-limit message, as in round 3.

Until that run, the new skills are **experimental**.

**Pilot result (2026-12-06):** the baseline passed every hidden check on all 7 tasks (98/98), so all were dropped and no main run followed. See docs/GAP_PILOT_RESULTS.md.

**Second pilot (implicit requirements):** the requirement is in the workspace, not in the prompt. Plan and decision rule: docs/PREREG_IMPLICIT_PILOT.md. Result: 1 of 7 tasks kept (imp-redact-logging, 1 of 2 runs logged personal data (fictional test data) without scrubbing); see docs/IMPLICIT_PILOT_RESULTS.md. Main run on that task (5 vs 5): 1 of 5 skill runs and 0 of 5 control runs leaked, so no benefit was shown (docs/IMPLICIT_MAIN_RESULTS.md).
