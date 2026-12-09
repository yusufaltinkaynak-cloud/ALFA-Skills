# Changelog

## 0.3.0 — 2026-12-06 (unreleased)

- Remove `alfa-map`, `alfa-notes` and `alfa-redact`: measured, no benefit, and map/notes cost more tokens than plain notes (docs/EVALUATION_MAP2.md, docs/EVALUATION_NOTES.md, docs/IMPLICIT_MAIN_RESULTS.md). Their evaluation code and results stay; re-running those rounds needs the skills from git history. `alfa-tester` is now opt-in: it made agents write more tests but not catch more bugs, and ran 2.5-4x longer. Fifteen skills remain; the default set has five.
- Remove `alfa-ultimate`: measured on Gemini, no benefit shown (docs/ULTIMATE_RESULTS.md). The harness keeps `--agents antigravity` and `--skill`; the results and plan stay for the record. Eighteen skills remain. `install` now removes skills it installed earlier that are no longer in the repository.
- alfa-ultimate test (docs/ULTIMATE_RESULTS.md, final for this design): primary not shown (ceiling: Gemini 1.000 with and without the skill on the 6 repair tasks). After re-running 41 of the 47 invalid Gemini runs, the secondary test over 18 tasks is also not shown (0.968 -> 0.996, p = 0.25); in one imp task the skill kept personal data out of a log (2 of 2 runs vs 0 of 2), an example, not evidence. Invalid Opus runs were not re-run. alfa-ultimate stays experimental.
- Add `alfa-ultimate` (opt-in, experimental): end-to-end working discipline with `scan.py`, which lists a project's rule lines, platform settings, released versions and helpers to reuse. The harness can now run Antigravity (`agy`) with deny rules on commands that do not start with python and on file tools outside the workspace (not a full sandbox; see the limits in the plan), and no paid credits (`--agents antigravity`, `--agy-model`, `--skill`). Test plan: docs/PREREG_ULTIMATE.md; analysis: `evals/harness/analyze_ultimate.py`.
- Main run, alfa-redact vs control on imp-redact-logging (docs/PREREG_IMPLICIT_MAIN.md, docs/IMPLICIT_MAIN_RESULTS.md): 1 of 5 skill runs and 0 of 5 control runs leaked. No benefit shown (the rule's descriptive harm signal fired on 1 vs 0, Fisher p = 0.5); alfa-redact stays experimental.
- Implicit-requirement task round (docs/PREREG_IMPLICIT_PILOT.md, `evals/tasks/imp/`): 7 tasks where the prompt does not state the requirement but the workspace does (a doc, the existing code or data). `test_implicit_*` checks; variants graded in `tests/test_imp_variants.py`. Pilot (docs/IMPLICIT_PILOT_RESULTS.md): 91/94 checks passed; one run of imp-redact-logging logged home paths, the user name and e-mail addresses without applying SUPPORT.md, so that task is kept and the other 6 are dropped.
- Gap task harvest (docs/PREREG_GAP_PILOT.md, docs/GAP_PILOT_RESULTS.md): 7 script-scored tasks for W1–W5. Sonnet without skills passed all 98 hidden checks, so no task was kept; the four new skills stay experimental.
- Weakness catalog (docs/WEAKNESSES.md). It lists 8 kinds of agent mistakes observed in this
  repository, from independent audits, CI and the CEO. Redesign plan in docs/REDESIGN.md.
- Add four experimental, not yet measured skills, each with a standard-library check:
  - `alfa-portable` (`portcheck.py`), for platform and encoding edge cases;
  - `alfa-claims` (`claimcheck.py`), for claims beyond the evidence;
  - `alfa-redact` (`leakscan.py`), for personal data in outputs;
  - `alfa-second-look`, an independent review with three standing questions.
- `alfa-tester`: pin expected values as fixed literals and check return codes.
- `install.py`: the default set is now architect, plain-notes, tester and the four new
  skills. The others are opt-in.
- Token diet (not yet measured):
  - Descriptions of 13 skills shortened, from 5,838 to about 3,100 characters. They load in
    every session. alfa-architect is unchanged, so its measured "supported" status still
    refers to the text it was measured with.
  - Ten skills gained a "Keep it proportionate" section. It keeps reading and write-up in
    proportion to the task and names the core check that is never skipped.
  - `install.py` now leaves out alfa-map and alfa-notes by default; use `--all` or
    `--skills` to include them. Copies from an earlier install are still updated.
  - A test caps description length.
  - The earlier evaluations of the changed skills used the old texts. Shorter descriptions
    may trigger less often; this was not measured.
- Add `alfa-plain-notes` (recommended, status assigned after the fact; the skill itself was
  not evaluated): installs the note-taking text of the `notes` arm (about 17 % fewer tokens
  in later sessions than no notes on Sonnet, pre-registered secondary comparison; no clear
  saving in round 1) into CLAUDE.md (`--file` for other agents); append-only, idempotent,
  keeps line endings and BOM. A test pins the text by hash to the measured one. The
  alfa-notes and alfa-map descriptions now send plain note requests to alfa-plain-notes;
  alfa-map no longer triggers on every code task.
- alfa-notes evaluation (pre-registered in docs/PREREG_NOTES.md, results in
  docs/EVALUATION_NOTES.md): 150 sessions on Sonnet, none excluded. No token saving vs
  control (×0.96, p = 0.35); ×1.15 the tokens of plain CLAUDE.md notes (Holm p = 0.003);
  equal quality. Plain notes vs control replicated: ×0.83 (p = 0.0005). alfa-notes stays
  experimental. run_seq.py now stops starting sessions after a usage-limit message.
- Add `alfa-notes` (experimental): lean successor to alfa-map. Notes in a
  marked block of CLAUDE.md (no extra calls to read them), `- fact [files]` lines hashed by
  script, SessionStart/PostToolUse hooks that report only stale notes, once per file
  version (`notes.py setup|init|stamp|check|hook`). alfa-map is kept unchanged so its
  measurements stay reproducible.
- alfa-map round 2 (pre-registered in docs/PREREG_MAP2.md, results in
  docs/EVALUATION_MAP2.md): 5-session harness (evals/map/deep.py) on larger projects, 150
  sessions on Sonnet, 11 of 30 sequences lost to a usage limit. No token saving vs control
  (×1.07, p = 0.25); map used ×1.21 the tokens of plain CLAUDE.md notes (Holm p = 0.009);
  fewer turns not confirmed (×0.85, p = 0.18); equal quality. alfa-map stays experimental.
  Records now keep uncached input, cache reads and cache writes apart.
- alfa-map evaluation (pre-registered in docs/PREREG_MAP.md, results in
  docs/EVALUATION_MAP.md): multi-session harness in evals/map/, 144 sessions. Sonnet:
  no token saving in later sessions (×1.07, p = 0.31), no cost saving (exploratory),
  equal quality, 29 % fewer turns (exploratory). Haiku: skill never triggered, yet the
  arm used +25 % tokens (secondary, cause unclear).
  alfa-map stays experimental. After the pilot, the alfa-map description was broadened
  and a CLAUDE.md pointer was added.
- Add `alfa-map` (experimental, not yet measured): a verified project map in
  `.alfa/map.md`, notes anchored to files by content hash, stale-note detection,
  note-by-note updates (`map.py`), optional Claude Code PostToolUse hook. Evaluation
  plan in docs/PREREG_MAP.md.
- Round 3 evaluation of deliverable quality (pre-registered in docs/PREREG_ROUND3.md):
  uncapped `log_speedup` and `n_tests` in the grader, two new optimize and two new
  tests tasks with 12 subtle mutants each, `evals/harness/analyze_r3.py`, blinding v3.
- Sonnet 5.5: optimizer +0.226 log10 speed-up (p = 0.0005), but only +0.059 (p = 0.12)
  on the new tasks, so it stays experimental (task-specific). Tester: kill rate 1.0 in
  both arms, more tests written. Haiku: no effect; skill loaded in 6/12 optimize and 0/6 tests runs. Task-design flaw
  found: the `r3-tests-4` reference accepts non-ASCII digits (disclosed in EVALUATION.md).
- Harness: home path is stripped before `skills_used` entries are truncated.

## 0.2.0 — 2026-12-04
- Add experimental debugger, integrator and migrator skills; collection now has eleven skills.
- Add six working-code evaluation tasks, deterministic hidden checks, executable
  reference solutions and a predeclared model/skill comparison pilot.
- Scope repair experiments to the target skill; randomize run order, record task
  hashes and submissions, and terminate CLI child processes before grading timeouts.
- Archive all 24 Sonnet/Haiku pilot runs: both arms solve 6/6 tasks for both
  models. Sonnet loads 6/6 skills (+10.4% mean tokens); Haiku loads 0/6. No
  added success benefit demonstrated; all three remain experimental. Codex
  preflight could not use its shell, so it was not scored.
- Round 2 evaluation with short, plain requests (pre-registered in
  docs/PREREG_SHORT_PROMPTS.md): 16 short tasks reusing the final workspaces and
  graders, free-form grading via blinded judge, `evals/harness/analyze_short.py`.
- Sonnet 5.5: pooled +0.037 (p = 0.0035), lower spread; `alfa-architect` +0.20
  (Holm p = 0.040) is now marked supported on Sonnet with short requests. Haiku:
  no significant effect (skill loaded in 24/48 runs). Other seven skills stay
  experimental.

## 0.1.0 — 2026-12-02
- Eight skills: architect, scientist, auditor, security, tester, optimizer, memory, director.
- Installer for Claude Code and Codex (user or project level) with safe uninstall.
- Spec validator, version check, unit tests, GitHub Actions on Linux and Windows.
- Evaluation harness (isolated with/without-skill runs, blind graders, bootstrap and
  permutation statistics), 8 dev tasks and 16 held-out final tasks.
- First evaluation (Claude Sonnet 5.5, Claude Haiku 5.5, Codex): all eight skills
  marked experimental; `alfa-architect` is the most promising (same direction on all
  three agents, not significant after Holm correction). See docs/EVALUATION.md.
- Blind judging fix: sentences that reveal the arm are removed from judge input
  (`common.blind`, version 2), run directories no longer contain the arm label,
  run records store `~` instead of the home directory plus `repo_commit` and
  `skills_sha256`; all final rubric scores were re-judged
  (`evals/harness/regrade_blind.py`).
- Skill descriptions rewritten after dev round 1 so that auditor, security and
  optimizer are actually triggered.
