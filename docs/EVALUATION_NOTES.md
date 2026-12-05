# alfa-notes evaluation, round 3 (2026-12-05, pre-registered)

Question: does alfa-notes save tokens? It keeps short notes in a marked `CLAUDE.md` block
and uses script hooks to report stale notes.

- Plan and hypotheses: [PREREG_NOTES.md](PREREG_NOTES.md).
- Raw records: [`results/raw/notes3/`](../results/raw/notes3/).
- Summary table: [`results/notes3-summary.md`](../results/notes3-summary.md).
- Earlier rounds (alfa-map): [EVALUATION_MAP.md](EVALUATION_MAP.md),
  [EVALUATION_MAP2.md](EVALUATION_MAP2.md).

**Setup**
- **Projects and tasks:** the same as round 2. `orders` and `grid`, about 10,100 lines
  each, 5 sessions per sequence, a staleness probe before session 4.
- **Arms:**
  - `control`;
  - `notes`, a `CLAUDE.md` asking for notes (unchanged from round 2);
  - `anotes`, with alfa-notes installed and `notes.py setup` run (notes block plus
    SessionStart and PostToolUse hooks).
- **Run:** Claude Code with Sonnet 5.5, CLI 2.1.333, commit c69cd1c. 5 sequences per
  project and arm: 30 sequences, 150 sessions. All records have identical skill and eval
  fingerprints.

**Run health: complete.** All 150 sessions ran. There was no usage limit, no timeout and
no harness or API error, so no sequence was excluded. The probe was live in every sequence.

## Pre-registered results (Sonnet 5.5)

| | Effect, anotes vs comparison | 95% CI | p | Holm p | Sequences |
|---|---|---|---|---|---|
| **H1** tokens, sessions 2–5, vs control | ×0.96 | ×0.88–×1.03 | 0.35 | 0.35 | 20 |
| **H2** tokens, sessions 2–5, vs plain notes | **×1.15** | ×1.08–×1.23 | 0.0015 | **0.003** | 20 |
| **H3** pass rate vs control | 1.00 vs 1.00 | lower bound 0.00 | non-inferior | – | 20 |

**H1 does not hold.** alfa-notes did not use significantly fewer tokens than control.

**H2 is significant in the opposite direction.** alfa-notes used about 15 % more tokens
than plain notes (Holm p = 0.003). By the pre-registered rule this counts as evidence
against alfa-notes.

**Quality was equal.** All 150 sessions passed, and no agent was caught by the probe.

### Secondary results (pre-registered, uncorrected)

| | Effect | 95% CI | p |
|---|---|---|---|
| **Plain notes vs control**, tokens, sessions 2–5 (replication of round 2) | **×0.83** | ×0.77–×0.90 | **0.0005** |
| anotes vs control, USD, sessions 2–5 | ×0.91 | ×0.85–×0.98 | 0.037 |
| anotes vs control, turns, sessions 2–5 | ×0.84 | ×0.72–×0.97 | 0.14 |
| anotes vs control, tokens, sessions 1–5 | ×1.02 | ×0.95–×1.09 | 0.58 |
| anotes vs control, wall time, sessions 2–5 | ×1.06 | ×0.93–×1.27 | 0.75 |
| anotes vs notes, USD, sessions 2–5 | ×1.12 | ×1.05–×1.19 | 0.0047 |

- The plain-notes saving from round 2 replicated, this time as a pre-registered comparison
  with a fresh sample: about 17 % fewer tokens than control in sessions 2–5.
- Across the two rounds, the cheapest arm was the simplest one: a `CLAUDE.md` with
  note-taking guidance and no tooling.

### Where the extra tokens went

These figures are exploratory (sessions 2–5, mean per session):

| | control | notes | anotes |
|---|---|---|---|
| Cache reads | 228.0k | 189.7k | 219.4k |
| Cache writes | 17.4k | 14.1k | 15.2k |
| Output | 2.2k | 1.8k | 2.1k |
| Turns | 11.2 | 9.0 | 9.0 |
| Reads before the first edit | 4.7 | 3.7 | 1.6 |
| `CLAUDE.md` changed by agent or hook (sessions 2–5) | – | 20 of 40 | 36 of 40 |

- alfa-notes took as few turns as plain notes and read the least before its first edit.
  Yet it carried more context per turn.
- The clearest visible difference is upkeep. In the alfa-notes arm `CLAUDE.md` changed in 36
  of 40 later sessions, against 20 of 40 with plain notes. The alfa-notes count includes
  hash stamping by the hooks, not only edits by the agent. The notes file was about the same size
  (about 1.5 kB vs 1.4 kB).
- Likely sources of the extra context are the edits themselves (reading and rewriting
  `CLAUDE.md`), the hash-laden anchor lists, and hook output. The context was not split by
  source, so this is not measured.

**Stamping worked; staleness reporting showed no benefit.**
- The hooks stamped anchors in every sequence.
- In `orders`, the owner note was updated after the probe.
- 5 of 10 sequences still ended with one stale note. In three `orders` sequences, session 5
  left a note stale without touching `CLAUDE.md`. The records do not show whether the hook
  reported it.
- Some anchors were left unstamped after session-final edits, probably made outside the
  Edit and Write tools that the hook watches. The next session start stamps them.
- As in rounds 1 and 2, the probe caught no agent in any arm, so this round gives no
  evidence that staleness reports improve accuracy.

## Status and what this means

- `alfa-notes` stays **experimental**: it saved no tokens, and it cost about 15 % more
  than plain notes.
- The measured, replicated result is about plain notes. A short `CLAUDE.md` section that
  asks the agent to keep notes, with clear guidance on what is worth noting, saved about
  17 % of tokens in later sessions. Quality was equal.
- In this setting, adding tooling on top (alfa-map in round 2, alfa-notes here) used
  significantly more tokens than plain notes. The cause was not measured; more note upkeep
  is one candidate.

## Limitations

- Two synthetic projects from one generator, with one model.
- The tasks were easy for Sonnet. The median session took about 24 s.
- The design and projects were chosen after rounds 1 and 2.
- The staleness probe never caught an agent in any round, so the value of staleness
  detection is untested. It could matter in longer-lived repositories where notes drift.
