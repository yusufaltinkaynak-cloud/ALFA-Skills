---
name: alfa-plain-notes
description: Adds a short note-taking section to CLAUDE.md so the agent keeps notes on facts that cost effort to learn in a project (traps, the file that really owns a behaviour, the command that actually works, couplings) and later sessions start with them. The text is the one that saved tokens in the pre-registered round-3 ALFA-Skills evaluation. No hooks, scripts or extra files after setup. Use when asked to set up project notes, to make the agent remember what it learns about a codebase between sessions, or to cut tokens spent re-exploring a project.
license: MIT
metadata:
  author: ALFA-Skills
  version: "0.2.0"
  evaluation: "recommended (status assigned after the fact): its text saved about 17 % tokens in later sessions vs no notes on Sonnet, equal quality (pre-registered secondary comparison, p = 0.0005, docs/EVALUATION_NOTES.md); the skill itself was not evaluated"
---

# ALFA Plain Notes

Installs one short `CLAUDE.md` section and nothing else. The same text was the `notes` arm
in three evaluation rounds:

- **Round 1** (3-session sequences, smaller projects): no clear saving (docs/EVALUATION_MAP.md).
- **Round 2** (5-session sequences): fewer tokens than no notes, but exploratory, chosen
  after seeing the data, with samples cut by a usage limit (docs/EVALUATION_MAP2.md).
- **Round 3:** pre-registered replication. About 17 % fewer tokens than no notes in
  sessions 2–5 (p = 0.0005), with equal quality (docs/EVALUATION_NOTES.md).

Both tools tested on top of it (alfa-map, alfa-notes) used significantly more tokens than
this plain section.

## Set up once

From the project root run `python <this-skill-folder>/scripts/plain_notes.py install`.
- With no `CLAUDE.md`, it creates one with exactly the measured text.
- Otherwise it appends the section to `CLAUDE.md`. It never rewrites existing text, keeps
  line endings, and does nothing if the section is already there.
- Claude Code reads `CLAUDE.md`, not `AGENTS.md`. For other agents use `--file AGENTS.md`,
  or run `plain_notes.py print` and add the text to their instruction file.

Tell the user which file changed.

## After setup

The section carries the rules, so later sessions do not need this skill. When you learn
something worth keeping, add one short note to that file. Keep notes on facts a competent
newcomer would get wrong. Skip summaries, file lists and anything the code or README
already says. Never write secrets or personal data.

## Limits of the evidence

- The saving was shown only with Claude Sonnet 5.5. It was measured on two synthetic
  projects of about 10,000 lines, over five-session sequences of easy tasks.
- The measured file held only this section. In a `CLAUDE.md` with other content, the effect
  was not measured.
- In the measured arm no skill was installed. An installed skill's description stays in
  context in every session, and that cost was not measured. After setup, this skill can be
  removed or disabled; the notes keep working without it.

## Bundled files

- [scripts/plain_notes.py](scripts/plain_notes.py): `install [--file NAME]`, `print`.
  Python standard library only.
