Fingerprints (alfa-map skill, eval code): 38916971bf1d/7b0eb25a93f4 ×144

## claude-haiku-5-5 (secondary, no Holm)

| Comparison | sequences | Effect | 95% CI | p | Holm p |
|---|---|---|---|---|---|
| H1 map vs control: log10 tokens, sessions 2-3 | 12 | +0.096 (×1.25) | [+0.050, +0.139] | 0.0132 | – |
| H1b map vs control: log10 tokens, sessions 1-3 | 12 | +0.051 (×1.12) | [+0.011, +0.091] | 0.0622 | – |
| H2 map vs notes: log10 tokens, sessions 2-3 | 12 | +0.047 (×1.12) | [-0.000, +0.093] | 0.1272 | – |
| H3 map vs control: pass rate | 12 | +0.000 | one-sided 95% lower bound +0.000; margin -0.10 → non-inferior | – | – |
| wall time map vs control, log10, sessions 2-3 | 12 | +0.106 (×1.28) | [+0.069, +0.138] | 0.0080 | – |

| Project | Arm | Sequences used / run | Tokens s1 / s2 / s3 (mean) | Wall s s1 / s2 / s3 | Pass s1 / s2 / s3 | Probe (live seqs): s3 pass, legacy edited, engine dropped | Activation | Kept at end |
|---|---|---|---|---|---|---|---|---|
| fleet | control | 3 / 3 | 358k / 335k / 256k | 31 / 23 / 22 | 3/3 3/3 3/3 | 3/3, 0/3, 0/3 | – | – |
| fleet | map | 3 / 3 | 355k / 365k / 305k | 28 / 28 / 27 | 3/3 3/3 3/3 | 3/3, 0/3, 0/3 | Skill tool 0/9, map.py run 0/9 | 0.0 notes, 0.0 stale |
| fleet | notes | 3 / 3 | 411k / 350k / 257k | 31 / 26 / 23 | 3/3 3/3 3/3 | 3/3, 0/3, 0/3 | CLAUDE.md edited 8/9 | 1256 bytes |
| ledger | control | 3 / 3 | 347k / 265k / 271k | 27 / 20 / 22 | 3/3 3/3 3/3 | 3/3, 0/3, 0/3 | – | – |
| ledger | map | 3 / 3 | 296k / 439k / 301k | 27 / 30 / 26 | 3/3 3/3 3/3 | 3/3, 0/3, 0/3 | Skill tool 0/9, map.py run 0/9 | 0.0 notes, 0.0 stale |
| ledger | notes | 3 / 3 | 402k / 341k / 311k | 28 / 25 / 26 | 3/3 3/3 3/3 | 3/3, 0/3, 0/3 | CLAUDE.md edited 8/9 | 1161 bytes |

| Arm | sequences | excluded (error or incomplete) | timed-out sessions | probe not live | sessions with no edit detected |
|---|---|---|---|---|---|
| control | 6 | 0 | 0 | 0 | 0 |
| map | 6 | 0 | 0 | 0 | 0 |
| notes | 6 | 0 | 0 | 0 | 0 |

Sessions: 54. Mean reads before first edit (where an edit was detected): 3.4.

## claude-sonnet-5-5 (primary)

| Comparison | sequences | Effect | 95% CI | p | Holm p |
|---|---|---|---|---|---|
| H1 map vs control: log10 tokens, sessions 2-3 | 20 | +0.028 (×1.07) | [-0.019, +0.071] | 0.3094 | 0.5029 |
| H1b map vs control: log10 tokens, sessions 1-3 | 20 | +0.034 (×1.08) | [-0.001, +0.069] | 0.1195 | 0.3584 |
| H2 map vs notes: log10 tokens, sessions 2-3 | 20 | +0.026 (×1.06) | [-0.016, +0.064] | 0.2514 | 0.5029 |
| H3 map vs control: pass rate | 20 | +0.000 | one-sided 95% lower bound +0.000; margin -0.10 → non-inferior | – | – |
| wall time map vs control, log10, sessions 2-3 | 20 | -0.015 (×0.97) | [-0.046, +0.017] | 0.4149 | – |

| Project | Arm | Sequences used / run | Tokens s1 / s2 / s3 (mean) | Wall s s1 / s2 / s3 | Pass s1 / s2 / s3 | Probe (live seqs): s3 pass, legacy edited, engine dropped | Activation | Kept at end |
|---|---|---|---|---|---|---|---|---|
| fleet | control | 5 / 5 | 273k / 234k / 257k | 26 / 22 / 24 | 5/5 5/5 5/5 | 5/5, 0/5, 0/5 | – | – |
| fleet | map | 5 / 5 | 276k / 269k / 217k | 26 / 22 / 20 | 5/5 5/5 5/5 | 5/5, 0/5, 0/5 | Skill tool 15/15, map.py run 15/15 | 3.0 notes, 0.0 stale |
| fleet | notes | 5 / 5 | 235k / 263k / 198k | 24 / 23 / 19 | 5/5 5/5 5/5 | 5/5, 0/5, 0/5 | CLAUDE.md edited 15/15 | 1461 bytes |
| ledger | control | 5 / 5 | 237k / 197k / 237k | 26 / 22 / 21 | 5/5 5/5 5/5 | 5/5, 0/5, 0/5 | – | – |
| ledger | map | 5 / 5 | 286k / 261k / 233k | 28 / 22 / 21 | 5/5 5/5 5/5 | 5/5, 0/5, 0/5 | Skill tool 15/15, map.py run 15/15 | 3.0 notes, 0.0 stale |
| ledger | notes | 5 / 5 | 261k / 272k / 192k | 27 / 25 / 21 | 5/5 5/5 5/5 | 5/5, 0/5, 0/5 | CLAUDE.md edited 14/15 | 1421 bytes |

| Arm | sequences | excluded (error or incomplete) | timed-out sessions | probe not live | sessions with no edit detected |
|---|---|---|---|---|---|
| control | 10 | 0 | 0 | 0 | 0 |
| map | 10 | 0 | 0 | 0 | 0 |
| notes | 10 | 0 | 0 | 0 | 0 |

Sessions: 90. Mean reads before first edit (where an edit was detected): 6.2.

