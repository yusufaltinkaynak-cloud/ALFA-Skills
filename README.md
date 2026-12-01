# ALFA-Skills

Eight engineering and research skills for AI agents — **each one measured** with
controlled with-skill vs without-skill experiments.

Skills follow the open [Agent Skills](https://agentskills.io) standard, so the
same folders work in Claude Code, OpenAI Codex and other compatible agents.
Türkçe özet: [README.tr.md](README.tr.md).

| Skill | What it makes the agent do | Bundled tools |
|-------|---------------------------|---------------|
| `alfa-architect` | Constraint-first architecture and technology choices, ADRs | decision matrix, ADR template |
| `alfa-scientist` | Hypotheses, confounder checks, null/permutation controls, calibrated verdicts | `permutation_test.py`, hypothesis record |
| `alfa-auditor` | Independent defect hunt with evidence, severity and confidence | defect taxonomy, `check_findings.py` |
| `alfa-security` | Threat model, source-to-sink tracing, authorisation sweep | `scan_sinks.py`, CWE checklist |
| `alfa-tester` | Spec-driven tests, strength measured by mutation testing | `mutate.py` |
| `alfa-optimizer` | Profile-first optimisation with identical-output checks | `bench.py`, playbook |
| `alfa-memory` | Decision log in the repo: decisions vs proposals vs reversals | `decisions.py` |
| `alfa-director` | Multi-agent plans: dependencies, one writer per file, independent verification | `check_plan.py` |

> **Evaluation status:** experiments are in progress. Results, including skills
> that show no benefit (marked *experimental*, with reasons), will be published
> in `results/` and `docs/EVALUATION.md`.

## Install

Requires Python 3.9+.

```bash
git clone https://github.com/<owner>/ALFA-Skills
cd ALFA-Skills
python scripts/install.py install                 # all skills, Claude Code + Codex, user level
python scripts/install.py install --agent claude --project path/to/repo   # one project only
python scripts/install.py install --skills alfa-auditor,alfa-tester      # a subset
python scripts/install.py list
python scripts/install.py uninstall               # removes only what it installed
```

Where skills go:

| Agent | User level | Project level |
|-------|-----------|---------------|
| Claude Code | `~/.claude/skills/` | `<repo>/.claude/skills/` |
| Codex | `~/.agents/skills/` | `<repo>/.agents/skills/` |

Claude Code users can also add the repo as a plugin marketplace:
`/plugin marketplace add <owner>/ALFA-Skills`, then `/plugin install alfa-skills`.

## Use

Skills trigger automatically when the task matches their description
("audit this module", "is this A/B result real?"). You can also name them:
"use alfa-security to review this endpoint". For a truly independent audit, run
`alfa-auditor` in a separate agent or session (Claude Code: the bundled
`agents/alfa-auditor.md` subagent).

## Develop

```bash
pip install pyyaml pytest
python scripts/validate.py        # Agent Skills spec + link checks
python scripts/check_versions.py
python -m pytest -q tests
```

Versioning: one version for the whole collection in `VERSION`, mirrored in
`.claude-plugin/*.json` and each skill's `metadata.version`; CI fails on mismatch.
See [CHANGELOG.md](CHANGELOG.md).

## Prior art

Role-based skill collections already exist; see [docs/PRIOR_ART.md](docs/PRIOR_ART.md)
for what we found and exactly what we claim.

## License

MIT
