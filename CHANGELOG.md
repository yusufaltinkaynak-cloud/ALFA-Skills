# Changelog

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
