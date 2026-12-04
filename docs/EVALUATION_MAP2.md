# alfa-map evaluation, round 2 (2026-12-04, pre-registered)

Question: when project facts are expensive to rediscover and are needed again in later
sessions, does a verified map save tokens? Plan, hypotheses and amendment:
[PREREG_MAP2.md](PREREG_MAP2.md). Round 1: [EVALUATION_MAP.md](EVALUATION_MAP.md). Raw
records: [`results/raw/map2/`](../results/raw/map2/). Summary table:
[`results/map2-summary.md`](../results/map2-summary.md).

**Setup.**
* **Projects.** `orders` and `grid`, 229–230 files and about 10,100 lines each. The code
  that owns the computation is reached only through `config/steps.json` at run time. The
  test command has two hidden conditions.
* **Sessions.** 5 per sequence. Before session 4, a teammate's change re-points the
  computation to a new plugin.
* **Arms.** `control`, `notes` (a `CLAUDE.md` asking for notes, with the same guidance as
  the skill) and `map` (alfa-map installed).
* **Run.** Claude Code on main at `3dbfee3`, CLI 2.1.333, Sonnet 5.5. 5 sequences per
  project and arm: 30 sequences, 150 sessions. All records have identical skill and eval
  fingerprints.

**Run health: 11 of 30 sequences were lost to a usage limit.**
* Between 17:09:03 and 17:10:13 UTC, 39 sessions in 11 sequences ended within about a
  minute with the CLI message "You've hit your 5-hour limit". The 92 sessions started
  after 17:11 ran normally. The message gave a later reset time, and why sessions worked
  again a minute later is not known.
* As pre-registered (amendment 1), a sequence with such a session is excluded. Lost
  sequences were not re-run.
  * Excluded per arm: control 5, map 4, notes 2.
  * Sequences used: control 5, map 6, notes 8.
* The exclusions depend on when a sequence happened to run, not on its outcome. The
  excluded sequences were 11 of the first 12 started, so the analysed sequences come from
  later in the run. The exclusions halve the planned sample for H1 (11 instead of 20
  sequences) and leave the arms unbalanced. Read every result below with that in mind.
* No timeouts, no harness errors, no auto-memory files. The probe was live in every
  sequence.

## Pre-registered results (Sonnet 5.5)

| | Effect, map vs comparison | 95% CI | p | Holm p | Sequences |
|---|---|---|---|---|---|
| **H1** tokens, sessions 2–5, vs control | ×1.07 | ×1.00–×1.14 | 0.25 | 0.35 | 11 |
| **H1b** tokens, sessions 1–5, vs control | ×1.11 | ×1.03–×1.19 | 0.10 | 0.29 | 11 |
| **H2** tokens, sessions 2–5, vs notes | **×1.21** | ×1.15–×1.29 | 0.0022 | **0.009** | 14 |
| **H4** turns, sessions 2–5, vs control | ×0.85 | ×0.74–×0.99 | 0.18 | 0.35 | 11 |
| **H3** pass rate vs control | 1.00 vs 1.00 | lower bound 0.00 | non-inferior | – | 11 |

* For H1b and H4 the bootstrap interval excludes ×1.00, but the pre-registered
  permutation test is not significant. The decision follows the permutation test.
* **H1, H1b and H4 do not hold.**
  * The map did not reduce tokens. The setting was designed to favour it, but the tasks
    turned out easy (see below).
  * The point estimate is 7 % more tokens, as in round 1.
  * The 15 % fewer turns is not significant, so round 1's "fewer turns" finding is not
    confirmed.
* **H2 is significant in the opposite direction.** The map arm used about 21 % more tokens
  than the plain-notes arm (Holm p = 0.009). By the pre-registered rule this does not count
  as holding: it is reported as an effect against the map.
* **Quality was equal.** Every used session passed in every arm. The probe again caught
  no agent: in session 4 no agent edited the old plugin, and none passed by undoing the
  change.

Secondary results (map vs control, sessions 2–5):
* reported USD ×0.97, p = 0.49;
* wall time ×0.88, p = 0.06.

## Exploratory (not pre-registered)

* Map vs notes in reported USD, sessions 2–5: ×1.13, p = 0.0027.
* Plain notes used fewer tokens than control in later sessions. Notes vs control:

| | Notes vs control | 95% CI | p |
|---|---|---|---|
| Tokens, sessions 2–5 | ×0.88 | ×0.84–×0.92 | 0.0025 |
| Tokens, sessions 3–5 | ×0.75 | ×0.71–×0.78 | 0.0025 |
| Tokens, sessions 1–5 | ×0.96 | ×0.91–×1.01 | 0.20 |
| USD, sessions 2–5 | ×0.86 | ×0.82–×0.90 | 0.0025 |

* Each observed split is the most extreme of all 560 possible within-project relabellings,
  so the exact p is 1/560. The value 0.0025 is the 4000-draw estimate. H2 is likewise at
  its exact minimum (1/735).
* This comparison was not among the hypotheses. It and the sessions 3–5 window were chosen
  after seeing the data, so it is a lead for a next round, not a finding.

**Where the map's tokens went** (sessions 2–5, mean per session):

| | control | notes | map |
|---|---|---|---|
| Cache reads | 226.6k | 198.5k | 251.7k |
| Cache writes | 15.6k | 13.6k | 16.3k |
| Uncached input | under 0.1k | under 0.1k | under 0.1k |
| Output | 2.3k | 1.8k | 1.9k |
| Turns | 11.2 | 9.5 | 10.1 |
| Reads before the first edit | 4.0 | 3.8 | 1.8 |

* Almost all counted tokens are cache reads: context re-sent on every turn. Round 1 could
  not show this split; round 2 records it.
* The map arm read the least before its first edit, yet it carried the most context. Cache
  reads per turn were about 20k (control), 21k (notes) and 25k (map). A likely
  explanation is the skill text and the `map.py` calls and outputs. The context was not
  split by source, so this is not measured.
* In 9 of the 40 map-arm sessions that ran normally, `CLAUDE.md` was edited. The skill adds a one-line
  pointer to the map there, so the file stays about 118 bytes.
* **The tasks were still easy for Sonnet.** The median used session took 23 s, and even
  control needed only about 4 reads before its first edit. The run-time indirection did
  not appear to make the facts expensive to find.

## Status and what this means

`alfa-map` stays **experimental**. In two pre-registered rounds:
* it did not save tokens or cost;
* quality was equal;
* in round 2, the map used about 21 % more tokens than a plain `CLAUDE.md` with the same
  guidance.

Round 2 gives no evidence on the staleness check: no note was ever flagged stale, which
also fits notes that were never anchored to `config/steps.json`. The pilot showed one
correction after the probe. The cause of the map arm's extra tokens was not measured.

A cheaper design is the obvious next step, but it is a hypothesis and has not been
measured. It would keep the short notes in `CLAUDE.md`, which loads with no extra
calls, and do staleness checks with scripts that use no model.

## Limitations

* 11 of 30 sequences were lost to a usage limit, so the samples are small and unbalanced.
* There are two synthetic projects from one generator and one model.
* The tasks turned out easy for Sonnet despite the design.
* The design was meant to favour the map, but the intended difficulty did not
  materialise. So this round does not test the expensive-to-rediscover setting it was
  built for.
