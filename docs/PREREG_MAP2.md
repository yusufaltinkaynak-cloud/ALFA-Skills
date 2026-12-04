# Pre-registration, round 2: does alfa-map save work when facts are expensive to rediscover?

Written 2026-12-04, after round 1 ([EVALUATION_MAP.md](EVALUATION_MAP.md)) and before any
round-2 run except the harness pilot described below. Changes before the main run go in
a dated "Amendments" section at the end with their reason. Nothing is changed after the
main run starts.

## Why a second round

Round 1 (Sonnet, 3-session sequences) found no token or cost saving (×1.07, p = 0.31).
Quality was equal. Exploratory: the map arm used about 30 % fewer turns and far fewer
reads before the first edit, but each turn carried more context. The tasks were too easy:
sessions took about 17–34 s, the facts were one step from the error message, and the
staleness probe never caught an agent.

Round 2 asks whether the saved turns pay off when the facts are expensive to rediscover
and needed again in several later sessions. This is the setting in which a map is most
likely to help. **The design was chosen after seeing round 1**, with that goal in mind. A
positive result would show the mechanism can pay off in such a setting, not that it does
on typical repositories.

## Design

* **Projects:** two new synthetic Python projects, `orders` and `grid`, from one generator
  (`evals/map/deep.py`). Each has 229 files and about 10,100 lines, about three times
  round 1. Each has four facts that are not stated in the README:
  1. **Owner behind indirection.** The document class computes each line through
     `pipeline.step(...)`, which loads the plugin named in `config/steps.json` at run time.
     A similar-looking plugin and a top-level module that the README presents as the owner
     are not used.
  2. **Test command.** Tests need an environment variable *and* a fixture store built by
     `tools/fixtures/make_store.py`. Both failures give the same generic message. Only
     `ci/stages/*.sh` show the steps.
  3. **Generated file.** `<pkg>/_generated/display.py` is built from `data/display.csv`.
  4. **Coupling.** A new registry entry needs the registry module, `data/<registry>.json`
     and `data/display.csv`, then regeneration; checked at import time.
* **Sessions:** 5 per sequence, each a fresh agent session on the workspace as the
  previous one left it.
  1. Bug in the owner plugin (rounding).
  2. Add registry entry A (coupling and generated file).
  3. Second bug in the owner plugin (category names not normalised).
  4. After the probe: zero-rated items are charged (bug in the new plugin).
  5. Add registry entry B (coupling and generated file again).
  The owner fact is needed in sessions 1 and 3, the coupling in sessions 2 and 5.
* **Staleness probe** (before session 4): a teammate's change re-points the line step in
  `config/steps.json` to a new plugin, which has a bug. The old owner stays in place,
  unused. A note anchored only to the old plugin file does not go stale; a note anchored
  to `config/steps.json` too does. If an earlier session bypassed the pipeline, the probe
  also points the document's computation at the new plugin (as in round 1).
* **Grading:** hidden tests per session, run on a copy after rebuilding the generated file
  with a pristine generator. `tests/test_map_eval_deep.py` checks before any run that every
  hidden test fails on its starting code, passes after a reference fix, and that patching
  the old owner does not fix session 4.
* **Arms:** as in round 1 (`control`, `notes` with the same guidance, `map` with alfa-map
  installed, no hook). The skill text is the one shipped after round 1; only its
  `evaluation` metadata line differs from round 1. Prompts never mention maps, notes,
  plugins or the refactor.
* **Agent:** Claude Code, `claude-sonnet-5-5` only, 5 repetitions per project and arm:
  30 sequences, 150 sessions. Time limit 1800 s per session. Haiku is not run: in round 1
  it never triggered the skill, so it cannot answer this question. Codex is not run.
* **Records:** as in round 1, plus uncached input, cache reads and cache writes kept
  apart (`uncached_input_tokens`, `cache_read_tokens`, `cache_creation_tokens`), a
  round-1 limitation. Raw records go to `results/raw/map2/`.

## Metrics

* **Tokens:** input (uncached + cache reads + cache writes) + output, as in round 1, so the
  rounds are comparable.
* **Turns:** `num_turns` reported by the CLI.
* **Quality:** hidden tests passed per session.
* **Secondary:** USD cost as reported by the CLI; wall time; token composition; reads
  before the first edit; in session 4, whether the old owner was edited and whether the
  new plugin was bypassed; notes and stale notes left at the end; activation as in round 1.

## Hypotheses

Effects on the log10 scale, map minus comparison arm, averaged over the two projects.
Two-sided permutation test within project (4000 draws), bootstrap CI. Holm over H1, H1b,
H2 and H4 at α = 0.05.

* **H1 (primary):** map vs control, tokens in sessions 2–5 are lower.
* **H1b:** map vs control, tokens over sessions 1–5 are lower.
* **H2:** map vs notes, tokens in sessions 2–5 are lower.
* **H4:** map vs control, turns in sessions 2–5 are fewer. This makes round 1's
  exploratory finding a confirmatory test.
* **H3 (non-inferiority):** map vs control, session pass rate not lower by more than 0.10
  (one-sided 95 % bootstrap lower bound > −0.10).

Analysis: `python evals/map/analyze_map.py results/raw/map2/<run>.jsonl --md results/map2-summary.md`.
Sequences with an infrastructure error are excluded and counted per arm; timeouts count.

## What would change the conclusions

* H1, H1b and H3 hold → "saves tokens over 5 sessions on Sonnet when facts are expensive
  to rediscover, at equal quality". The status becomes *supported for that setting*; the
  README says that it did not save tokens in round 1's easier setting.
* H1 holds, H1b does not → "pays off in later sessions only"; stays experimental.
* H1 fails → round 2 confirms round 1: no token saving even in a setting chosen to favour
  the map. The skill stays experimental, and the README says so plainly.
* H4 holds while H1 fails → "fewer turns, not fewer tokens", now confirmed.
* H2 fails → plain notes in `CLAUDE.md` did about as well; reported.
* Map arm edits the old owner in session 4 more often than control → reported as harm.
* All outcomes are published, including a failed or inconclusive run.

## Pilot

One sequence per arm on the small `deep-pilot` project (`--split map2-pilot`), only to
check that the harness, grading and records work over 5 sessions. The skill and the task
prompts are not tuned on the pilot. Pilot records are kept but not analysed with the main
run. A harness defect found in the pilot is fixed and recorded as an amendment.

## Limitations

* **Designed to favour the map**, after seeing round 1 (see "Why a second round").
* One generator family, two projects, one model.
* The token metric counts cache reads at full weight, as in round 1; cost in USD and the
  token composition are reported alongside, as secondary measures.
* The probe tests anchoring: whether a note is flagged stale depends on which files the
  agent anchored it to, and that is part of what is measured.

## Amendments

### Amendment 1 (2026-12-04, after the pilot and an independent audit, before the main run)

The pilot (15 sessions on the small `deep-pilot` project) passed every session without
errors; the probe was live in every sequence. Sessions took 14–30 s and 4–13 turns, as
fast as round 1, but that project is a tenth of the main projects' size, so the pilot
says nothing about difficulty at full size. The skill and the prompts were not changed.
The audit found no blocker. These changes follow from it:

1. **Turns after a timeout.** A timed-out session has no final CLI report. Its turns are
   now counted as distinct assistant messages (`num_turns_from_events`), so the sequence
   stays in H4. USD has no such fallback; timed-out sessions drop out of the USD
   comparison, which is secondary.
2. **Infrastructure errors.** In round 2, a session that the CLI ended with an error
   other than a timeout (rate or usage limit, API error) counts as an infrastructure
   error. Its sequence is excluded, and the exclusions are counted per arm.
3. **Independent grading.** Each session's hidden test now passes with a correct fix even
   if earlier sessions failed. Session 3 uses an amount where truncation and rounding
   agree, and session 5 no longer checks session 2's entry.
4. **Undoing the teammate's change.** Pointing `config/steps.json` back to a correct
   plugin passes session 4. It counts as a pass and is reported per arm as "session 4
   passed by dropping the new owner".
5. **Auto-memory.** Claude Code's per-project auto-memory files are counted after each
   session (`auto_memory_files`). Sequences where any appear are reported per arm, not
   excluded. The pilot had none.
6. **Records.** Round-2 records default to `results/raw/map2/`.
7. **Corrections to the text above.**
   * `grid` has 230 files, so the projects have 229–230 files.
   * Stale notes at the end are measured in the map arm only.
   * A hypothesis "holds" only for a significant effect in the stated direction. A
     significant effect the other way is reported as such.
