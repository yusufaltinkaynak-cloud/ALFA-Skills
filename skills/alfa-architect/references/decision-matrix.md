# Weighted decision matrix

1. List criteria from the ranked quality goals (5-7 max). Typical: fit to
   constraints, operational simplicity, cost (build + run), performance headroom,
   team familiarity, ecosystem maturity, reversibility / lock-in, security.
2. Give each criterion a weight (sum 100) reflecting the stated priorities.
3. Score each surviving alternative 1-5 per criterion, with a one-line reason.
4. Total = sum(weight x score). Report the table, then sanity-check: if the
   winner feels wrong, a weight is wrong — fix the weight openly, do not fudge
   scores.

| Criterion (weight) | Option A | Option B | Option C |
|--------------------|----------|----------|----------|
| Operational simplicity (30) | 5 — single binary | 2 — cluster | 3 |
| Cost (25) | ... | ... | ... |
| **Total** | | | |

## Hard-constraint elimination table (before scoring)
| Constraint | A | B | C |
|------------|---|---|---|
| Runs offline | yes | no -> eliminated | yes |

## Reversal cost scale
- Low: swap behind an interface in days.
- Medium: weeks; data migration needed.
- High: months; rewrite or vendor lock-in.
