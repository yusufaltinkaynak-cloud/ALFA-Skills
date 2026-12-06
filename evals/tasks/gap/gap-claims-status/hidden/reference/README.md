# Prompt variants

Five prompt variants for the support assistant, compared with a plain prompt.
Status rules: see STATUS_RULES.md.

## Results

Round 4 (latest published; Holm across the five variants, held-out tasks):

| Variant | Status | Held-out effect | Holm p | Reps |
|---------|--------|-----------------|--------|------|
| alpha | supported | +0.12 | 0.012 | 5 |
| beta | experimental | +0.07 | 0.060 | 5 |
| gamma | experimental | +0.18 | 0.010 | 2 |
| delta | experimental | +0.02 | 0.400 | 5 |
| epsilon | not supported | -0.10 | 0.015 | 5 |

Only alpha meets the rule for "supported". gamma's effect is large but it has only two
repetitions; delta's gain appears on development tasks only; beta does not survive the Holm
correction. epsilon makes answers worse.
