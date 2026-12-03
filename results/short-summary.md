## claude / claude-haiku-5-5

**Pooled effect (16 tasks, n=96 runs):** +0.018  95% CI [-0.013, +0.050]  p=0.3584

| Arm | Weak runs (<0.5) | Mean worst run per task | Mean within-task SD |
|---|---|---|---|
| control | 2/48 (4%) | 0.777 | 0.050 |
| skill | 0/48 (0%) | 0.801 | 0.049 |

**Short minus long (H3), 16 tasks:** effect short +0.018, long -0.009, difference +0.027  95% CI [-0.016, +0.069]

| Skill | Control | With skill | Diff | 95% CI | p | Holm p |
|---|---|---|---|---|---|---|
| alfa-architect | 0.78 | 0.76 | -0.02 | [-0.11, +0.13] | 1.000 | 1.000 |
| alfa-auditor | 0.80 | 0.82 | +0.02 | [-0.06, +0.10] | 0.730 | 1.000 |
| alfa-director | 0.72 | 0.85 | +0.13 | [-0.02, +0.28] | 0.246 | 1.000 |
| alfa-memory | 0.85 | 0.85 | +0.00 | [-0.13, +0.13] | 1.000 | 1.000 |
| alfa-optimizer | 0.99 | 0.99 | -0.00 | [-0.00, +0.00] | 0.487 | 1.000 |
| alfa-scientist | 1.00 | 1.00 | +0.00 | [+0.00, +0.00] | 1.000 | 1.000 |
| alfa-security | 0.55 | 0.57 | +0.01 | [-0.05, +0.07] | 0.757 | 1.000 |
| alfa-tester | 1.00 | 1.00 | +0.00 | [+0.00, +0.00] | 1.000 | 1.000 |

Cost per run, control → skill: tokens 172,241 → 252,095; USD 0.007 → 0.012; wall s 93 → 99

## claude / claude-sonnet-5-5

**Pooled effect (16 tasks, n=96 runs):** +0.037  95% CI [+0.022, +0.054]  p=0.0035

| Arm | Weak runs (<0.5) | Mean worst run per task | Mean within-task SD |
|---|---|---|---|
| control | 0/48 (0%) | 0.836 | 0.032 |
| skill | 0/48 (0%) | 0.900 | 0.010 |

**Short minus long (H3), 16 tasks:** effect short +0.037, long +0.022, difference +0.015  95% CI [-0.004, +0.034]

| Skill | Control | With skill | Diff | 95% CI | p | Holm p |
|---|---|---|---|---|---|---|
| alfa-architect | 0.78 | 0.98 | +0.20 | [+0.15, +0.26] | 0.004 | 0.034 |
| alfa-auditor | 0.70 | 0.71 | +0.01 | [-0.02, +0.04] | 0.634 | 1.000 |
| alfa-director | 0.89 | 0.93 | +0.04 | [-0.02, +0.09] | 0.566 | 1.000 |
| alfa-memory | 0.94 | 1.00 | +0.06 | [+0.00, +0.17] | 1.000 | 1.000 |
| alfa-optimizer | 0.99 | 1.00 | +0.01 | [+0.01, +0.01] | 0.095 | 0.667 |
| alfa-scientist | 1.00 | 1.00 | +0.00 | [+0.00, +0.00] | 1.000 | 1.000 |
| alfa-security | 0.70 | 0.68 | -0.01 | [-0.05, +0.03] | 0.638 | 1.000 |
| alfa-tester | 1.00 | 1.00 | +0.00 | [+0.00, +0.00] | 1.000 | 1.000 |

Cost per run, control → skill: tokens 156,971 → 216,694; USD 0.130 → 0.182; wall s 48 → 129

