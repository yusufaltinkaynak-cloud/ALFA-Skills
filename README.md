# ALFA-Skills

Nineteen engineering and research skills for AI agents, with controlled
with-skill vs without-skill evaluations and explicit experimental status.

Skills follow the open [Agent Skills](https://agentskills.io) standard, so the
same folders work in Claude Code, OpenAI Codex and other compatible agents.
Türkçe özet: [README.tr.md](README.tr.md).

| Skill | What it makes the agent do | Bundled tools |
|-------|---------------------------|---------------|
| `alfa-architect` | Constraint-first architecture and technology choices, ADRs | decision matrix, ADR template |
| `alfa-scientist` (opt-in) | Hypotheses, confounder checks, null/permutation controls, calibrated verdicts | `permutation_test.py`, hypothesis record |
| `alfa-auditor` (opt-in) | Independent defect hunt with evidence, severity and confidence | defect taxonomy, `check_findings.py` |
| `alfa-security` (opt-in) | Threat model, source-to-sink tracing, authorisation sweep | `scan_sinks.py`, CWE checklist |
| `alfa-tester` | Spec-driven tests, strength measured by mutation testing | `mutate.py` |
| `alfa-optimizer` (opt-in) | Profile-first optimisation with identical-output checks | `bench.py`, playbook |
| `alfa-memory` (opt-in) | Decision log in the repo: decisions vs proposals vs reversals | `decisions.py` |
| `alfa-debugger` (opt-in) | Reproduce failures, isolate causes, verify repairs | focused workflow |
| `alfa-integrator` (opt-in) | Connect components with explicit boundary contracts | focused workflow |
| `alfa-migrator` (opt-in) | Preserve data and behavior across version transitions | focused workflow |
| `alfa-map` (opt-in) | Verified project map in the repo, updated note by note; stale notes flagged by content hash | `map.py`, optional hook |
| `alfa-plain-notes` | Adds the note-taking section that saved tokens in evaluation to CLAUDE.md; nothing runs after setup | `plain_notes.py` (install only) |
| `alfa-notes` (opt-in) | Lean successor to alfa-map: short notes in a marked CLAUDE.md block; a hook script, not the model, flags stale notes | `notes.py` (hooks) |
| `alfa-director` (opt-in) | Multi-agent plans: dependencies, one writer per file, independent verification | `check_plan.py` |
| `alfa-portable` (new) | Code that works on Windows, macOS and Linux: encodings, line endings, paths, interpreters | `portcheck.py` |
| `alfa-claims` (new) | Reports and PR texts that claim no more than their evidence | `claimcheck.py` |
| `alfa-redact` (new, measured once, benefit not shown) | Aims to keep home paths, e-mail addresses or names out of commits, records or published files | `leakscan.py` |
| `alfa-second-look` (new) | Independent review before done, with three standing questions authors miss | reviewer brief |
| `alfa-ultimate` (opt-in, new, measured, benefit not shown) | End-to-end discipline: read the project's rules first, find unstated requirements, verify before done | `scan.py` |

The four new skills before alfa-ultimate each target a gap observed in this repository ([docs/WEAKNESSES.md](docs/WEAKNESSES.md));
alfa-redact was measured once, on one task, and showed no benefit (1 of 5 runs with the skill leaked personal data, 0 of 5 without; [docs/IMPLICIT_MAIN_RESULTS.md](docs/IMPLICIT_MAIN_RESULTS.md)); the other three are not measured yet ([docs/REDESIGN.md](docs/REDESIGN.md)). alfa-ultimate was measured on Gemini and showed no benefit: on the primary repair tasks Gemini already scored full marks without it, and the secondary test over all tasks was not significant either (p = 0.25; [docs/ULTIMATE_RESULTS.md](docs/ULTIMATE_RESULTS.md)). The default set is the skills with a
measured benefit plus those that target a catalogued gap. Skills marked opt-in showed no
lasting measured benefit or cost more tokens; `install.py` installs them only with `--all` or
`--skills`. When you re-run `install` over an older default install, opt-in skills you did not
choose by name are removed (reinstall any with `--skills <name>`).

Status labels: **experimental** = no measured benefit yet; **supported** = a pre-registered
test passed after correction; **recommended** = the content it installs showed a measured
benefit, but the label was assigned after the fact and the skill itself was not evaluated
(`alfa-plain-notes`).

> **Original eight skills — evaluation status (round 2, short requests):** when the user writes a short,
> plain request instead of a detailed brief, the skills raised scores on Claude
> Sonnet 5.5 (pooled +0.037, p = 0.0035, pre-registered) and made runs more
> consistent. Most of the gain is `alfa-architect` (+0.20, significant after
> correction), now marked *supported on Sonnet with short requests*. No
> significant effect on Haiku, which loaded a skill in only half of the runs.
> The other seven skills remain experimental. Skills cost about 40 % more tokens.
>
> **Round 3 (deliverable quality, no score cap):** on Sonnet, `alfa-optimizer`
> delivered faster code (about 1.7× on the geometric mean over 4 tasks,
> p = 0.0005, pre-registered), but almost all of it came from the two tasks that
> raised the question; on two new tasks the gain was small and not significant, so
> the optimizer stays experimental. `alfa-tester` made Sonnet write about a third
> more tests but did not catch more bugs (all mutants caught in both arms). Wall time
> rose 2.5–4× on Sonnet.
>
> **Round 1 (v0.1.0, detailed prompts): all eight skills experimental.** On 16
> held-out tasks (two per skill), no skill showed an improvement that survives
> correction for testing eight skills. The most promising is `alfa-architect`
> (higher checklist scores on Claude Sonnet 5.5, Claude Haiku 5.5 and Codex;
> p = 0.020 / 0.013 on Claude, not significant after correction), and its gain
> comes mostly from two points the skill explicitly asks for: comparing
> alternatives and stating an exit path. The other skills showed no measurable
> benefit, mostly because the agent already scored at the ceiling without them.
> Almost all skills cost extra tokens. Full numbers, raw data, a blind-judging
> correction and limitations: [docs/EVALUATION.md](docs/EVALUATION.md).

**alfa-map (experimental, measured twice, no saving found):** keeps short, verified notes about a codebase in
`.alfa/map.md` so later sessions do not re-explore it. Each note is anchored to files by
content hash, so changed files flag the note as stale; the map is updated one note at a
time, never rewritten. Prior work found that LLM-generated context files did not raise
agents' success and raised cost by over 20 % ([Gloaguen et al., 2026](https://arxiv.org/abs/2602.11988)),
so the map deliberately holds no overview. Result of the pre-registered evaluation
([docs/EVALUATION_MAP.md](docs/EVALUATION_MAP.md)): over 3-session sequences on Sonnet
the map **did not reduce tokens or cost**. It used 7 % more tokens (not significant),
and quality was equal. It did change behaviour: about 30 % fewer turns and far less
searching before the first edit (exploratory; the fewer turns were not confirmed in round 2). On Haiku the skill never triggered, yet the arm
with it installed used about 25 % more tokens (small secondary run; cause unclear).
A second, pre-registered round with 5-session sequences on larger projects
([docs/EVALUATION_MAP2.md](docs/EVALUATION_MAP2.md)) again found **no token saving**
(×1.07, not significant), and the map used about 21 % more tokens than a plain `CLAUDE.md`
with the same note-taking guidance (Holm p = 0.009). Quality was equal. 11 of 30 sequences
were lost to a usage limit, so the samples are small.

**alfa-notes (experimental, measured once, no saving found):** the lean redesign that
follows from those results. Notes sit in a marked block of `CLAUDE.md`, and a Claude Code hook
adds content hashes and reports a note only when a file it rests on has changed; the script
never calls a model. In a pre-registered round ([docs/EVALUATION_NOTES.md](docs/EVALUATION_NOTES.md),
150 sessions, Sonnet) it **did not save tokens** against no notes (×0.96, not significant) and
used about 15 % more tokens than plain notes (Holm p = 0.003); quality was equal.

**What did save tokens: plain notes.** A short `CLAUDE.md` section asking the agent to keep
notes, with guidance on what is worth noting, used about 17 % fewer tokens than no notes in
later sessions (pre-registered replication, p = 0.0005; first seen in round 2). In rounds 2 and 3,
tooling on top of that (alfa-map, alfa-notes) used significantly more tokens than plain notes;
the cause was not measured.

**alfa-plain-notes (recommended, status assigned after the fact):** installs exactly that
plain section (`plain_notes.py install`), with no hooks or scripts afterwards. The text was
measured, the skill itself was not. The saving was shown on Sonnet only; round 1 (shorter
sequences) showed no clear saving. The measured file held only this section, so the effect
in a `CLAUDE.md` with other content was not measured.

Three additions in v0.2.0: **alfa-debugger** (root-cause fixes),
**alfa-integrator** (component boundaries), and **alfa-migrator** (safe version
transitions). All three are experimental; see the [repair pilot](docs/EVALUATION_REPAIR.md).
In 24 pilot runs Sonnet and Haiku each solved all six tasks with and without
the target skill available. Sonnet loaded the skills and used 10.4% more tokens;
Haiku did not load them. No added success benefit was demonstrated. Codex was
not scored because its local file-tool preflight failed.

## Install

Requires Python 3.9+.

```bash
git clone https://github.com/yusufaltinkaynak-cloud/ALFA-Skills
cd ALFA-Skills
python scripts/install.py install                 # default set, Claude Code + Codex, user level
python scripts/install.py install --all           # also the opt-in skills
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
`/plugin marketplace add yusufaltinkaynak-cloud/ALFA-Skills`, then `/plugin install alfa-skills`.
The plugin installs all nineteen skills, including the opt-in ones.

**Keeping token use down.** Every installed skill's description is loaded in every session,
and runs that used skills cost more tokens (about 40 % more on Sonnet in round 2). So:
- Install only the skills you use (`--skills`). The default set has seven skills: architect,
  plain-notes, tester and the four new ones. It leaves out the opt-in skills.
- Run `alfa-plain-notes` once per project. Its text gave the only significant token saving
  measured (the skill itself was not evaluated). After setup you may uninstall it; the notes
  keep working.
- In the next release the descriptions are about half as long, and ten skills ask the agent
  to keep reading and write-up in proportion to the task. Neither change has been measured.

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
