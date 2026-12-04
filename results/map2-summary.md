Fingerprints (alfa-map skill, eval code): 2e3cec968637/4585b5e935dc ×150
Round 2: 5 sessions per sequence, staleness probe before session 4.

## claude-sonnet-5-5 (primary)

| Comparison | sequences | Effect | 95% CI | p | Holm p |
|---|---|---|---|---|---|
| H1 map vs control: log10 tokens, sessions 2-5 | 11 | +0.029 (×1.07) | [-0.001, +0.057] | 0.2534 | 0.3509 |
| H1b map vs control: log10 tokens, sessions 1-5 | 11 | +0.045 (×1.11) | [+0.012, +0.075] | 0.0957 | 0.2872 |
| H2 map vs notes: log10 tokens, sessions 2-5 | 14 | +0.083 (×1.21) | [+0.059, +0.109] | 0.0022 | 0.0090 |
| H4 map vs control: log10 turns, sessions 2-5 | 11 | -0.070 (×0.85) | [-0.133, -0.005] | 0.1755 | 0.3509 |
| H3 map vs control: pass rate | 11 | +0.000 | one-sided 95% lower bound +0.000; margin -0.10 → non-inferior | – | – |
| wall time map vs control, log10, sessions 2-5 | 11 | -0.054 (×0.88) | [-0.080, -0.027] | 0.0637 | – |
| USD map vs control, log10, sessions 2-5 | 11 | -0.012 (×0.97) | [-0.036, +0.011] | 0.4864 | – |
| turns map vs notes, log10, sessions 2-5 | 14 | +0.016 (×1.04) | [-0.056, +0.096] | 0.7626 | – |

| Project | Arm | Sequences used / run | Tokens s1 / s2 / s3 / s4 / s5 (mean) | Wall s s1 / s2 / s3 / s4 / s5 | Pass s1 / s2 / s3 / s4 / s5 | Probe (live seqs): s4 pass, old owner edited, new owner dropped | Activation | Kept at end |
|---|---|---|---|---|---|---|---|---|
| grid | control | 3 / 5 | 246k / 240k / 237k / 234k / 236k | 25 / 21 / 27 / 25 / 26 | 3/3 3/3 3/3 3/3 3/3 | 3/3, 0/3, 0/3 | – | – |
| grid | map | 2 / 5 | 289k / 224k / 271k / 229k / 264k | 30 / 21 / 21 / 18 / 22 | 2/2 2/2 2/2 2/2 2/2 | 2/2, 0/2, 0/2 | Skill tool 10/10, map.py run 10/10 | 3.0 notes, 0.0 stale |
| grid | notes | 5 / 5 | 297k / 274k / 182k / 201k / 157k | 26 / 26 / 18 / 20 / 16 | 5/5 5/5 5/5 5/5 5/5 | 5/5, 0/5, 0/5 | CLAUDE.md edited 15/25 | 1369 bytes |
| orders | control | 2 / 5 | 233k / 237k / 295k / 275k / 215k | 25 / 27 / 28 / 25 / 21 | 2/2 2/2 2/2 2/2 2/2 | 2/2, 0/2, 0/2 | – | – |
| orders | map | 4 / 5 | 320k / 324k / 253k / 219k / 329k | 31 / 27 / 21 / 20 / 26 | 4/4 4/4 4/4 4/4 4/4 | 4/4, 0/4, 0/4 | Skill tool 20/20, map.py run 20/20 | 3.0 notes, 0.0 stale |
| orders | notes | 3 / 5 | 319k / 353k / 196k / 218k / 159k | 30 / 30 / 20 / 20 / 17 | 3/3 3/3 3/3 3/3 3/3 | 3/3, 0/3, 0/3 | CLAUDE.md edited 10/15 | 1432 bytes |

Token composition, sessions 2-5, mean per session (k tokens; exploratory):

| Arm | uncached input | cache read | cache write | output | turns | reads before first edit |
|---|---|---|---|---|---|---|
| control | 0.0 | 226.6 | 15.6 | 2.3 | 11.2 | 4.0 |
| notes | 0.0 | 198.5 | 13.6 | 1.8 | 9.5 | 3.8 |
| map | 0.0 | 251.7 | 16.3 | 1.9 | 10.1 | 1.8 |

| Arm | sequences | excluded (error or incomplete) | timed-out sessions | probe not live | sessions with no edit detected | CLI/API-error sessions | sequences with auto-memory files | session 4 passed by dropping the new owner |
|---|---|---|---|---|---|---|---|---|
| control | 10 | 5 | 0 | 0 | 21 | 21 | 0 | 0 |
| map | 10 | 4 | 0 | 0 | 9 | 10 | 0 | 0 |
| notes | 10 | 2 | 0 | 0 | 8 | 8 | 0 | 0 |

Sessions: 150. Mean reads before first edit (where an edit was detected): 3.1.

