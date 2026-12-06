# How a variant gets its status

Each round compares every variant with the baseline on held-out tasks.

- **supported**: held-out effect above 0, Holm-adjusted held-out p below 0.05 (Holm across
  all variants of the round), and at least 3 repetitions.
- **not supported**: held-out effect below 0 with Holm-adjusted held-out p below 0.05.
- **experimental**: everything else.

Results on development tasks (tasks the variants were tuned on) never decide a status.
A status describes the latest round only; earlier rounds do not carry over.
