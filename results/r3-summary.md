## claude-haiku-5-5

| Comparison | runs | Effect (skill − control) | 95% CI | p |
|---|---|---|---|---|
| H1 optimizer, log10 speed-up, 4 tasks | 24 | -0.008 | [-0.057, +0.034] | 0.7741 |
| … new tasks only (optimize-3, -4) | 12 | +0.017 | [-0.044, +0.077] | 0.7201 |
| H2 tester, mutant kill rate, 2 tasks | 12 | -0.194 | [-0.500, -0.042] | 0.1017 |
| tester, number of test functions | 11 | +7.417 | [+0.000, +14.333] | 0.0992 |

| Task | Arm | Metric per run | Mean tokens | Mean wall s | Mean metric per 100k tokens |
|---|---|---|---|---|---|
| r3-optimize-1 | control | 88x, 94x, 95x | 217,227 | 100 | 0.937 |
| r3-optimize-1 | skill | 95x, 94x, 96x | 195,813 | 259 | 1.282 |
| r3-optimize-2 | control | 183x, 181x, 180x | 211,142 | 364 | 2.237 |
| r3-optimize-2 | skill | 102x, 187x, 179x | 376,936 | 676 | 1.720 |
| r3-optimize-3 | control | 14281x, 15081x, 16092x | 198,204 | 519 | 4.038 |
| r3-optimize-3 | skill | 14613x, 15254x, 14298x | 394,484 | 617 | 1.125 |
| r3-optimize-4 | control | 109x, 128x, 171x | 254,930 | 67 | 0.888 |
| r3-optimize-4 | skill | 173x, 158x, 120x | 205,896 | 87 | 2.084 |
| r3-tests-3 | control | 1.00, 1.00, 1.00 | 332,765 | 56 | 0.305 |
| r3-tests-3 | skill | 1.00, 1.00, 1.00 | 514,958 | 79 | 0.194 |
| r3-tests-4 | control | 1.00, 1.00, 1.00 | 370,663 | 62 | 0.291 |
| r3-tests-4 | skill | 0.00, 0.92, 0.92 | 520,583 | 111 | 0.116 |

Skill loaded in 6/18 skill-arm runs.

## claude-sonnet-5-5

| Comparison | runs | Effect (skill − control) | 95% CI | p |
|---|---|---|---|---|
| H1 optimizer, log10 speed-up, 4 tasks | 40 | +0.226 | [+0.163, +0.286] | 0.0005 |
| … new tasks only (optimize-3, -4) | 20 | +0.059 | [-0.004, +0.129] | 0.1205 |
| H2 tester, mutant kill rate, 2 tasks | 20 | +0.000 | [+0.000, +0.000] | 1.0000 |
| tester, number of test functions | 20 | +6.600 | [+4.100, +9.000] | 0.0010 |

| Task | Arm | Metric per run | Mean tokens | Mean wall s | Mean metric per 100k tokens |
|---|---|---|---|---|---|
| r3-optimize-1 | control | 94x, 86x, 94x, 90x, 93x | 192,166 | 83 | 1.230 |
| r3-optimize-1 | skill | 280x, 277x, 281x, 283x, 343x | 289,918 | 860 | 0.884 |
| r3-optimize-2 | control | 171x, 155x, 170x, 168x, 166x | 161,679 | 97 | 1.508 |
| r3-optimize-2 | skill | 176x, 437x, 149x, 535x, 512x | 209,611 | 401 | 1.273 |
| r3-optimize-3 | control | 14616x, 15068x, 15015x, 13780x, 14715x | 272,155 | 561 | 1.620 |
| r3-optimize-3 | skill | 18040x, 20710x, 14987x, 15164x, 14716x | 268,770 | 562 | 1.654 |
| r3-optimize-4 | control | 166x, 176x, 103x, 173x, 238x | 180,805 | 47 | 1.340 |
| r3-optimize-4 | skill | 163x, 206x, 164x, 179x, 263x | 200,442 | 165 | 1.168 |
| r3-tests-3 | control | 1.00, 1.00, 1.00, 1.00, 1.00 | 174,171 | 37 | 0.580 |
| r3-tests-3 | skill | 1.00, 1.00, 1.00, 1.00, 1.00 | 204,749 | 154 | 0.492 |
| r3-tests-4 | control | 1.00, 1.00, 1.00, 1.00, 1.00 | 170,899 | 40 | 0.594 |
| r3-tests-4 | skill | 1.00, 1.00, 1.00, 1.00, 1.00 | 177,681 | 143 | 0.567 |

Skill loaded in 30/30 skill-arm runs.

