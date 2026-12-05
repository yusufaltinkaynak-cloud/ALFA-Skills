---
name: alfa-notes
description: Keeps short, verified project notes (traps, the file that really owns a behaviour, the command that actually works, couplings) in a marked block of CLAUDE.md, which loads with every session, so reading them needs no tool call; a script, not the model, flags notes whose files changed. Use only when the user asks for notes checked for staleness by script or hooks, and when a stale note is reported; for plain project notes use alfa-plain-notes, which installs the plain CLAUDE.md notes that were cheaper in measurement.
license: MIT
metadata:
  author: ALFA-Skills
  version: "0.2.0"
  evaluation: "experimental; no token saving vs control and about 15 % more tokens than plain CLAUDE.md notes on Sonnet (pre-registered, see docs/EVALUATION_NOTES.md)"
---

# ALFA Notes

The lean successor to alfa-map. In two measured rounds a separate map file read through
a script saved nothing, and plain notes in `CLAUDE.md` were cheaper (docs/EVALUATION_MAP2.md).
So the notes sit where the agent already looks, and checking them costs no model calls.
Measured (docs/EVALUATION_NOTES.md): it saved no tokens and cost about 15 % more than plain
notes (cause not measured). Plain notes saved about 17 % against no notes.

## Set up once

Run `python <this-skill-folder>/scripts/notes.py setup` from the project root. It adds the
notes block to `CLAUDE.md` (or `AGENTS.md` if only that exists) and two Claude Code hooks to
`.claude/settings.json`. Tell the user it changed those two files.
Without hooks (other agents), run `notes.py stamp` after adding notes and
`notes.py check` at the start of a task instead.

## Writing notes

The block in `CLAUDE.md` carries the rules, so later sessions do not need this skill.
In short:
- Add a line only for a fact that cost real effort and a newcomer would get wrong.
  Not file lists, summaries or anything the code or README already says.
- One fact per line, under about 300 characters, ending with the files that would make
  it false if they changed: `- Tests need ORDERS_PROFILE=ci and the store from tools/fixtures/make_store.py. [tools/fixtures/make_store.py, Makefile]`
- Write paths relative to the project root, without hashes; the hook adds them.
- Keep the block small: past about 40 lines, delete notes that became obvious.
- No secrets or personal data.

## When a note is reported stale

The hooks print stale notes at session start and right after you edit a file a note
rests on; when nothing is stale they print nothing. A stale note is a lead, not a fact:
check the one thing it claims. Then fix the text and write its files again without
hashes, or delete the line. Edit single lines; never rewrite the block.

## Bundled files

- [scripts/notes.py](scripts/notes.py): `init`, `stamp`, `check`, `hook`, `setup`.
  Python standard library only; never calls a model.
