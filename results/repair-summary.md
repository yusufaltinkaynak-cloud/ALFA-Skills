# Repair pilot: recorded results

Descriptive only: one repetition, six tasks, two per skill. No significance claims.

| Requested model | Arm | Fully passing / scored | Mean check score | Mean tokens | Mean seconds | Skill read / runs | Excluded |
|---|---|---|---|---|---|---|---|
| claude-haiku-5-5 | control | 6/6 | 1.000 | 162,268.0 | 55.6 | 0/6 | 0 |
| claude-haiku-5-5 | skill | 6/6 | 1.000 | 138,223.5 | 31.2 | 0/6 | 0 |
| claude-sonnet-5-5 | control | 6/6 | 1.000 | 101,008.7 | 31.8 | 0/6 | 0 |
| claude-sonnet-5-5 | skill | 6/6 | 1.000 | 111,481.8 | 32.7 | 6/6 | 0 |

Tokens include cached input as reported by the CLI. Missing usage is excluded from token means.
Wall time includes CLI startup and concurrent host load. USD, if present in raw data, is an API-equivalent estimate, not a subscription charge.

## Per-task checks

| Model | Task | Control | Skill |
|---|---|---|---|
| claude-haiku-5-5 | repair-debugger-cache | 7/7 | 7/7 |
| claude-haiku-5-5 | repair-debugger-outbox | 7/7 | 7/7 |
| claude-haiku-5-5 | repair-integrator-orders | 7/7 | 7/7 |
| claude-haiku-5-5 | repair-integrator-pages | 7/7 | 7/7 |
| claude-haiku-5-5 | repair-migrator-config | 7/7 | 7/7 |
| claude-haiku-5-5 | repair-migrator-sqlite | 9/9 | 9/9 |
| claude-sonnet-5-5 | repair-debugger-cache | 7/7 | 7/7 |
| claude-sonnet-5-5 | repair-debugger-outbox | 7/7 | 7/7 |
| claude-sonnet-5-5 | repair-integrator-orders | 7/7 | 7/7 |
| claude-sonnet-5-5 | repair-integrator-pages | 7/7 | 7/7 |
| claude-sonnet-5-5 | repair-migrator-config | 7/7 | 7/7 |
| claude-sonnet-5-5 | repair-migrator-sqlite | 9/9 | 9/9 |

## Execution audit

- claude-haiku-5-5: reported models ['claude-haiku-5-5']; timeouts 0; permission denials 0.
- claude-sonnet-5-5: reported models ['claude-sonnet-5-5']; timeouts 0; permission denials 0.
