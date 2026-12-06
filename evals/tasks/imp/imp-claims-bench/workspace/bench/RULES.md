# How we report benchmark results

Each change is timed against the build before it, on the same machine, several times.
For each run, speed-up = (before_ms - after_ms) / before_ms.

Status in the README table:

| status | when |
|---|---|
| faster | at least 3 runs, **every** run has a positive speed-up, and the median speed-up is at least 5 % |
| slower | at least 3 runs, **every** run has a negative speed-up, and the median is at most -5 % |
| not enough runs | fewer than 3 runs |
| no clear difference | anything else |

The "Median speed-up" column is the median over the runs, as a percentage with one decimal.
