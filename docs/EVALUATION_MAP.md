# alfa-map evaluation (2026-12-04, pre-registered)

Question: if the agent keeps a verified map of a project, do later sessions cost fewer tokens?
Plan, hypotheses and amendments: [PREREG_MAP.md](PREREG_MAP.md). Raw records:
[`results/raw/map/`](../results/raw/map/). Summary table: [`results/map-summary.md`](../results/map-summary.md).

**Setup.**
* **Projects.** Two synthetic Python projects, `ledger` and `fleet` (89 files and about
  3,450 lines each), each with four non-obvious facts.
* **Sessions.** Each sequence has 3 fresh sessions with hidden tests. A scripted refactor
  between sessions 2 and 3 makes a session-1 fact false.
* **Arms.**
  * `control`: nothing extra.
  * `notes`: a `CLAUDE.md` asking for notes, with the same "what to note" advice.
  * `map`: alfa-map installed.
* **Runs.** Claude Code on main at `9ef2159`, CLI 2.1.333.
  * Sonnet 5.5 (primary): 5 sequences per project and arm, 30 sequences, 90 sessions.
  * Haiku 5.5: 3 sequences per project and arm, 18 sequences, 54 sessions.
* **Run health.** No infrastructure errors, no timeouts, and the probe was live in every
  sequence. All 144 sessions ran with identical skill and eval fingerprints. The Haiku
  records show `+dirty` because the Sonnet raw file had just been written. Skill and eval
  fingerprints are identical across all records, so that file did not touch the tested code.

## Pre-registered results

| | Sonnet 5.5 (primary) | Haiku 5.5 (secondary) |
|---|---|---|
| **H1** map vs control, tokens in sessions 2–3 | ×1.07, 95% CI ×0.96–×1.18, p = 0.31, Holm p = 0.50 | ×1.25, p = 0.013 |
| **H1b** map vs control, tokens in sessions 1–3 | ×1.08, p = 0.12, Holm p = 0.36 | ×1.12, p = 0.06 |
| **H2** map vs notes, tokens in sessions 2–3 | ×1.06, p = 0.25, Holm p = 0.50 | ×1.12, p = 0.13 |
| **H3** pass rate, map vs control | 1.00 vs 1.00, non-inferior | 1.00 vs 1.00, non-inferior |
| Wall time, sessions 2–3 | ×0.97, p = 0.41 | ×1.28, p = 0.008 |
| Skill loaded / `map.py` run (map arm) | 30/30 / 30/30 sessions | 0/18 / 0/18 |
| `CLAUDE.md` edited (notes arm) | 29/30 sessions | 16/18 |
| Staleness probe: session 3 passed / legacy edited / refactor reverted | 30/30 / 0/30 / 0/30 | 18/18 / 0/18 / 0/18 |

**H1, H1b and H2 do not hold.** On Sonnet the map did not reduce tokens in later
sessions. The point estimate is 7 % more tokens, which is not significant. Quality was
equal: every session passed in every arm.

On Haiku the skill was never loaded, yet the map arm used about 25 % more tokens than
control. This is a secondary model with 3 sequences per cell, and p = 0.013 is
uncorrected. The arm differs from control in two ways: the skill's description is in
context, and the skill files sit inside the workspace, where recursive searches can hit
them. Most of the difference comes from one cell (ledger, session 2), and session-1
tokens were lower than control. The cause is not established.

## Where the tokens went (exploratory, not pre-registered)

| Sonnet, sessions 2–3 | control | notes | map |
|---|---|---|---|
| Turns per session | 15.0 | 15.4 | 10.7 |
| Read/Grep/Glob calls before the first edit | 8.8 | 9.2 | 2.7 |
| Tokens per turn (mean of per-session ratios) | 17.0k | 15.7k | 24.6k |
| USD per sequence (all 3 sessions, as reported by the CLI) | 0.327 | 0.321 | 0.333 |

* **Map vs control on Sonnet, sessions 2–3:**
  * 29 % fewer turns (×0.71, 95% CI ×0.59–×0.84, p = 0.004);
  * reported cost unchanged (×1.01, CI ×0.94–×1.09).
* **Map vs notes on Sonnet, sessions 2–3:** ×0.68 turns, p = 0.0025.

**What this means:**
* The map **did change how the agent worked**. With the map, Sonnet went to the right
  files almost directly and needed about 30 % fewer turns. The plain `CLAUDE.md` notes
  did not have this effect, even though they held the same facts.
* Fewer turns did not make the session cheaper here. About 99 % of the counted tokens are
  input, i.e. context re-sent on every turn. The records do not separate cache reads from
  new input. More context per turn offset the fewer turns. That context was plausibly the
  skill text and the `map.py` output, but this was not measured.
* The tasks were too easy to show more:
  * Sessions took about 17–34 s.
  * The facts were cheap to rediscover: an error message and `tools/ci.sh` point to the
    test variable.
  * Every arm passed every session.
  * The staleness probe never caught anyone: no agent edited the outdated legacy module,
    because the failing test led to the new engine.
* With harder or longer tasks, the saved turns could outweigh the extra context. This
  is a hypothesis for a next round, not a result.

## Status

`alfa-map` stays **experimental**, as pre-registered. The measured result in this setting
is: no token or cost saving, equal quality, fewer turns (exploratory).

On Haiku the skill did not trigger. The broad trigger added after the pilot (amendment 8)
may have a price on models that do not use it: on Haiku the installed skill coincided
with about 25 % more tokens, cause not established.

## Limitations

These come from the pre-registration, plus what the run showed:
* There are two synthetic projects from one generator.
* The tasks were too easy, so there is a ceiling on quality, and the probe (live in every
  sequence) never caught an agent.
* The skill's trigger was tuned on the pilot.
* The token metric counts cache reads at full weight. Cost in USD is shown only as an
  exploratory measure.
* Codex was not run.
