---
name: alfa-map
description: Keeps a small, verified map of a codebase in the repository (.alfa/map.md) so later sessions start from what was already learned instead of re-scanning the project. Each note is one non-obvious fact (where something really lives, the command that actually works, a trap, a coupling between files) anchored to the files it rests on with a content hash; notes whose files changed are flagged stale and checked before use. The map is updated one note at a time as work proceeds, never rewritten. Use at the start of any task that reads or changes code in a repository (fixing a bug, adding a feature, refactoring, running tests), whenever a .alfa/map.md file exists, and when asked to map, index or remember a codebase or keep project knowledge between sessions.
license: MIT
metadata:
  author: ALFA-Skills
  version: "0.2.0"
  evaluation: "experimental; no token saving on Sonnet in two pre-registered rounds, more tokens than plain CLAUDE.md notes in round 2; did not trigger on Haiku (see docs/EVALUATION_MAP.md, docs/EVALUATION_MAP2.md)"
---

# ALFA Map

A map is worth having only if reading it is cheaper than rediscovering what it
says. Generic repository overviews fail that test. In a 2026 study, LLM-generated
context files did not raise task success and raised cost by over 20 %, and
repository overviews did not help agents reach the relevant files sooner
(Gloaguen et al., arXiv:2602.11988). So this map holds only facts that
were expensive to learn and are not obvious from the code or the README, and it is
read selectively.

All commands below are `python <this-skill-folder>/scripts/map.py <command>`, run
from the project root. The map lives in `.alfa/map.md` and is committed with the code.

## At the start of a task

1. If `.alfa/map.md` does not exist, do not build one up front. Start the task
   normally; the map grows from the work (step 6). When you add the first note,
   also make sure the project's agent instruction file (`CLAUDE.md`, or `AGENTS.md`
   if that is what the project uses; create `CLAUDE.md` if neither exists) contains
   this one line, so later sessions find the map:
   `Project map: .alfa/map.md (kept with the alfa-map skill). Check the notes for the files you work on before exploring.`
2. Run `map.py show --for <files or folders you expect to touch>`, or
   `map.py show --grep <keyword>`. Do not read the whole map file.
3. Notes marked `[STALE]` or `[MISSING]` rest on files that changed since the note
   was written. Treat them as leads, not facts: check the one thing the note
   claims before relying on it.
4. Unmarked notes can be used directly. Still read the code you are about to change.

## While working

5. Do not explore just to fill the map. Note only what this task made you learn.
6. When you learn a fact worth keeping, add it at once with
   `map.py add "<fact>" --files <file(s) it rests on> --section <area>`.
   A fact is worth keeping when it cost real effort to find and a competent
   newcomer would likely get it wrong. Typical examples:
   * the place that really owns a behaviour, when names mislead
     (`billing/legacy.py`, not `billing/core.py`, computes VAT);
   * the command that actually runs the tests or the app, with required flags or
     environment;
   * a trap: generated files, a cache to clear, an order of operations, a flaky test;
   * a coupling: changing X requires changing Y.
7. Do not add things the code, file names or README already say, file lists,
   guesses, or task-specific details nobody needs again. One fact per note, one
   or two sentences, under 400 characters.

## After changing code

8. Run `map.py check --files <files you changed>`. For each note listed:
   * still true → `map.py confirm <id>`;
   * partly wrong → `map.py edit <id> --text "<corrected fact>"` (add `--files` if
     its anchors moved);
   * no longer true or no longer useful → `map.py drop <id> --reason "<why>"`.
   Never rewrite the map file by hand or regenerate it; change single notes.
9. Before finishing, `map.py check` must list no stale note you could have fixed.
   Mention in your summary which notes you added, edited or dropped.

## Rules

- The map is a cache of verified knowledge, not documentation. When the map and
  the code disagree, the code wins; fix the note.
- Anchor every note to the smallest set of files that would make it false if they
  changed. A note anchored to a folder goes stale when files are added or removed.
- Keep the map small: past about 100 notes, drop notes that are now obvious.
- No secrets, credentials or personal data in notes.

## Bundled files

- [scripts/map.py](scripts/map.py): `show`, `check`, `add`, `edit`, `confirm`,
  `drop`, `stats`. Python standard library only.
- [scripts/hook.py](scripts/hook.py) and [references/hook.md](references/hook.md):
  optional Claude Code hook that flags stale notes right after an edit.
