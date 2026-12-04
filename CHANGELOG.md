# Changelog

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

## Unreleased — 2026-12-04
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
