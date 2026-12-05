# Pre-registration, round 3: does alfa-notes save tokens?

Written 2026-12-05, before any round-3 session except the pilot described below. Changes
before the main run go in a dated "Amendments" section at the end, with their reason.
Nothing is changed after the main run starts.

## Why this round

* **alfa-map (two rounds).** It saved no tokens. In round 2 it used about 21 % more tokens
  than a plain `CLAUDE.md` with the same note-taking guidance (Holm p = 0.009).
* **Plain notes (round 2, exploratory).** They used fewer tokens than control in sessions
  2–5 (×0.88, exact p = 1/560). That comparison was chosen after seeing the data.
* **alfa-notes.** It was designed from those results. Notes sit in a marked `CLAUDE.md`
  block that loads with every session, and a script adds content hashes. Hooks
  (SessionStart, PostToolUse) report a note only when a file it rests on has changed, and
  the script never calls a model.

The question: does alfa-notes keep the saving of plain notes, and does its staleness
reporting cost little or nothing on top?

**The design was chosen after seeing rounds 1 and 2**, and so were the projects. A positive
result shows the mechanism works in this setting, not on typical repositories.

## Design

Projects, tasks, sessions, probe, grading and agent settings are as in round 2
([PREREG_MAP2.md](PREREG_MAP2.md)):

* **Projects:** `orders` and `grid` from `evals/map/deep.py`.
* **Sessions:** 5 per sequence. The staleness probe runs before session 4.
* **Grading:** the same hidden tests.
* **Agent:** Claude Code with `claude-sonnet-5-5`, a time limit of 1800 s per session,
  and project settings loaded.

**Arms**

| Arm | What the agent gets |
|---|---|
| `control` | Nothing extra. |
| `notes` | `CLAUDE.md` with note-taking guidance (unchanged from round 2). |
| `anotes` | `skills/alfa-notes` copied to `.claude/skills/alfa-notes`, then `notes.py setup` run as a user would. This writes the notes block, with its built-in guidance, to `CLAUDE.md` and the two hooks to `.claude/settings.json`. |

* Prompts never mention notes, maps or skills.
* **Size:** 5 repetitions per project and arm, so 30 sequences and 150 sessions. Order is
  shuffled (seed 29), with 3 workers.
* **Records:** go to `results/raw/notes3/`. They are the round-2 records plus the
  alfa-notes counts at the end of each session:
  * notes;
  * anchors stamped;
  * anchors left unstamped;
  * untracked lines;
  * notes stale now.

## Usage limits

Round 2 lost 11 of 30 sequences to a usage limit. Two rules address this:

1. When any session ends with a usage-limit message, the harness starts no further
   session. Sequences with such a session are excluded, as in round 2.
2. If the run stops early, it may be topped up later with one or more further runs on the
   same commit. A top-up runs only the missing (project, arm) sequences, until each cell
   has 5 sequences that are not excluded or the CEO stops the run. All runs are pooled.
   The analysis refuses to pool records with different skill or eval fingerprints.

## Hypotheses

* **Scale and test.** Effects are on the log10 scale, as the anotes arm minus the
  comparison arm, averaged over the two projects. The test is a two-sided permutation
  test within project (4000 draws), with a bootstrap CI.
* **Correction.** Holm over H1 and H2 at α = 0.05.
* **Decision rule.** A hypothesis holds only if it is significant after Holm and the effect
  has the stated direction. A significant effect in the other direction is reported as
  evidence against alfa-notes.

| | Hypothesis | Measure |
|---|---|---|
| **H1** | anotes uses fewer tokens than control | Sessions 2–5 summed per sequence |
| **H2** | anotes uses fewer tokens than plain notes | Sessions 2–5 summed per sequence |
| **H3** | anotes is non-inferior to control in pass rate | One-sided 95 % bootstrap lower bound above −0.10 |

H2 is the hard test. Because the hooks print nothing while notes hold, the expected
difference from plain notes is small. "No significant difference" in H2 is not evidence of
equality.

**Secondary, with no correction:**
* Comparisons with control in the anotes arm: tokens in sessions 1–5, turns, USD and wall
  time.
* USD, anotes vs notes.
* Notes vs control in tokens, sessions 2–5. This is a pre-registered replication of the
  round-2 exploratory finding.
* Activation:
  * whether the hooks stamped the anchors;
  * notes left at the end;
  * stale notes.
* In session 4, whether the old owner was edited.

## Pilot

Before the main run, one sequence per project in the anotes arm (10 sessions) is run.
It checks three things:

* the hooks fire under the harness, shown by anchors stamped with no agent action;
* the sessions pass;
* nothing in the setup breaks the agent.

Pilot records are kept apart (`results/raw/notes3-pilot/`) and are not analysed. If the
pilot shows a defect, the fix and its reason are written below as an amendment before the
main run.

## Analysis

`python evals/map/analyze_map.py results/raw/notes3/*.jsonl --md results/notes3-summary.md`
(round 3 is read from the records).

## Amendments

* **2026-12-05, pilot result (no change).** Run `results/raw/notes3-pilot/20261205-122730-ecaf.jsonl`,
  commit 18b3278.
  * All 10 sessions passed.
  * The hooks fired under the harness. Every anchor the agent wrote was stamped, with none
    left unstamped.
  * Each sequence ended with 3 notes, none stale.
  * In `orders`, the note on the owner was updated after the probe to name the new plugin.
  * No defect was found, so the design and code are unchanged.
