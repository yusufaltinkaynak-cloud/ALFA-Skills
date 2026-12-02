---
name: alfa-memory
description: Preserves project history and decisions in the repository so any person or agent can recover them later. Extracts real decisions (not proposals or open questions) from conversations, notes or commits, records them in a dated DECISIONS.md log with reasons, rejected alternatives and status, marks superseded decisions, and answers "why did we do X?" from the log. Use when asked to record, log, remember or document decisions, write meeting notes or a project history, update a decision log or ADRs, or recall why something was decided.
license: MIT
metadata:
  author: ALFA-Skills
  version: "0.1.0"
  evaluation: "experimental (see docs/EVALUATION.md)"
---

# ALFA Memory

Memory that lives only in a chat is lost. Write decisions where the project
lives (the repository), in a format a stranger can read a year later.

## What counts as a decision

Classify every candidate item before recording it:

- **Decision** — someone with authority agreed on a course of action
  ("we will", "approved", "go with X"). Record it.
- **Proposal** — suggested but not agreed ("maybe we should", "what if").
  Do not record as a decision; list under open items if still alive.
- **Rejected** — explicitly turned down. Record as a rejected alternative of the
  related decision, with the reason.
- **Reversed / superseded** — a later decision replaces an earlier one. Record
  the new one and mark the old one `superseded by D-x`; never delete history.
- **Open question / action item** — record separately with an owner if known.

The last word wins: read the whole source before classifying, because a later
message often reverses an earlier "decision".

## Procedure

1. Read the full source (conversation, notes, PR thread, commits).
2. List candidate items with the exact quote and the speaker/date.
3. Classify each item as above. When unsure whether something was agreed,
   record it as an open question, not a decision.
4. Append to `DECISIONS.md` using [assets/decision-log.md](assets/decision-log.md):
   id, date, decision, why, alternatives rejected (with reasons), decided by,
   status, source. Use [scripts/decisions.py](scripts/decisions.py) to add,
   search and supersede entries consistently.
5. When asked "why X?", search the log first and answer with the entry id and
   its recorded reason. If the log has no entry, say so instead of guessing.

## Rules

- Dates are absolute (2026-03-14), never "yesterday" or "last week".
- Quote or closely paraphrase the reason that was actually given; do not invent
  reasons that sound plausible.
- Keep secrets, credentials and personal data out of the log.
- One decision per entry; link related entries by id.
- Never rewrite or delete old entries; supersede them.

## Bundled scripts

Scripts live in this skill's own `scripts/` folder (next to this file). Run them with `python <this-skill-folder>/scripts/<name>.py ...` from the project directory; they need only the Python standard library.
