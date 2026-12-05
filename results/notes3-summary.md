Fingerprints (alfa-notes skill, eval code): 349e2a26227d/135527f3b103 ×150
Round 3: 5 sessions per sequence, staleness probe before session 4.

## claude-sonnet-5-5 (primary)

| Comparison | sequences | Effect | 95% CI | p | Holm p |
|---|---|---|---|---|---|
| H1 anotes vs control: log10 tokens, sessions 2-5 | 20 | -0.018 (×0.96) | [-0.054, +0.014] | 0.3534 | 0.3534 |
| H2 anotes vs notes: log10 tokens, sessions 2-5 | 20 | +0.061 (×1.15) | [+0.034, +0.089] | 0.0015 | 0.0030 |
| H3 anotes vs control: pass rate | 20 | +0.000 | one-sided 95% lower bound +0.000; margin -0.10 → non-inferior | – | – |
| wall time anotes vs control, log10, sessions 2-5 | 20 | +0.026 (×1.06) | [-0.032, +0.104] | 0.7503 | – |
| tokens anotes vs control, log10, sessions 1-5 | 20 | +0.009 (×1.02) | [-0.021, +0.039] | 0.5814 | – |
| turns anotes vs control, log10, sessions 2-5 | 20 | -0.076 (×0.84) | [-0.144, -0.013] | 0.1445 | – |
| USD anotes vs control, log10, sessions 2-5 | 20 | -0.039 (×0.91) | [-0.070, -0.008] | 0.0372 | – |
| USD anotes vs notes, log10, sessions 2-5 | 20 | +0.048 (×1.12) | [+0.023, +0.075] | 0.0047 | – |
| tokens notes vs control, log10, sessions 2-5 (replicates round-2 exploratory) | 20 | -0.080 (×0.83) | [-0.114, -0.047] | 0.0005 | – |

| Project | Arm | Sequences used / run | Tokens s1 / s2 / s3 / s4 / s5 (mean) | Wall s s1 / s2 / s3 / s4 / s5 | Pass s1 / s2 / s3 / s4 / s5 | Probe (live seqs): s4 pass, old owner edited, new owner dropped | Activation | Kept at end |
|---|---|---|---|---|---|---|---|---|
| grid | anotes | 5 / 5 | 335k / 283k / 262k / 202k / 201k | 33 / 26 / 26 / 21 / 20 | 5/5 5/5 5/5 5/5 5/5 | 5/5, 0/5, 0/5 | CLAUDE.md edited 24/25, unstamped anchors left 10 | 3.0 notes, 0.2 stale |
| grid | control | 5 / 5 | 258k / 258k / 242k / 250k / 243k | 24 / 26 / 25 / 24 / 25 | 5/5 5/5 5/5 5/5 5/5 | 5/5, 0/5, 0/5 | – | – |
| grid | notes | 5 / 5 | 310k / 299k / 204k / 187k / 164k | 28 / 27 / 20 / 19 / 18 | 5/5 5/5 5/5 5/5 5/5 | 5/5, 0/5, 0/5 | CLAUDE.md edited 16/25 | 1467 bytes |
| orders | anotes | 5 / 5 | 336k / 384k / 223k / 176k / 163k | 29 / 58 / 24 / 20 / 17 | 5/5 5/5 5/5 5/5 5/5 | 5/5, 0/5, 0/5 | CLAUDE.md edited 22/25, unstamped anchors left 8 | 3.0 notes, 0.8 stale |
| orders | control | 5 / 5 | 276k / 239k / 256k / 230k / 264k | 30 / 24 / 25 / 20 / 22 | 5/5 5/5 5/5 5/5 5/5 | 5/5, 0/5, 0/5 | – | – |
| orders | notes | 5 / 5 | 354k / 252k / 177k / 197k / 165k | 29 / 22 / 20 / 19 / 18 | 5/5 5/5 5/5 5/5 5/5 | 5/5, 0/5, 0/5 | CLAUDE.md edited 14/25 | 1404 bytes |

Token composition, sessions 2-5, mean per session (k tokens; exploratory):

| Arm | uncached input | cache read | cache write | output | turns | reads before first edit |
|---|---|---|---|---|---|---|
| control | 0.0 | 228.0 | 17.4 | 2.2 | 11.2 | 4.7 |
| notes | 0.0 | 189.7 | 14.1 | 1.8 | 9.0 | 3.7 |
| anotes | 0.0 | 219.4 | 15.2 | 2.1 | 9.0 | 1.6 |

| Arm | sequences | excluded (error or incomplete) | timed-out sessions | probe not live | sessions with no edit detected | CLI/API-error sessions | sequences with auto-memory files | session 4 passed by dropping the new owner |
|---|---|---|---|---|---|---|---|---|
| anotes | 10 | 0 | 0 | 0 | 0 | 0 | 0 | 0 |
| control | 10 | 0 | 0 | 0 | 0 | 0 | 0 | 0 |
| notes | 10 | 0 | 0 | 0 | 0 | 0 | 0 | 0 |

Sessions: 150. Mean reads before first edit (where an edit was detected): 3.3.

