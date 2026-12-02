Our job scheduler reads durations like `timeout: 1h 30m` from YAML configs,
and the CLI prints them back with `format_duration`. Both functions live in
`durations.py` in this folder. The behaviour we promise users is:

**parse_duration(text) -> int (seconds)**
- One or more components `<digits><unit>`; units are `w` (7 days), `d`, `h`,
  `m`, `s`. Units are case-insensitive. Whitespace is allowed between and
  around components and between a number and its unit (`"1h30m"`,
  `" 1 h 30 m "` both work).
- Units must appear from largest to smallest, each at most once:
  `"30m 1h"` and `"1h 1h"` are errors.
- Empty or whitespace-only input, unknown units, a number without a unit,
  signs, decimals, or any other junk raise `ValueError`. A non-string
  argument raises `TypeError`.
- `"0s"` is valid and means 0.

**format_duration(seconds, max_units=None) -> str**
- Components largest first, separated by single spaces, zero components
  omitted: `5400 -> "1h 30m"`, `90061 -> "1d 1h 1m 1s"`, `604800 -> "1w"`.
- `0 -> "0s"`. Negative numbers raise `ValueError`; non-integers (including
  `bool` and `float`) raise `TypeError`. `max_units < 1` raises `ValueError`.
- With `max_units=n`, only the `n` consecutive units starting at the largest
  non-zero unit are kept (zero units inside that window are still omitted
  from the text). The smallest kept unit is rounded **half-up** using the
  dropped remainder, and a carry propagates upwards:
  `5400, 1 -> "2h"`, `5399, 1 -> "1h"`, `90, 1 -> "2m"`, `3599, 1 -> "1h"`,
  `3601, 2 -> "1h"` (window is h and m; 0m is omitted).

We're about to rewrite the parser for better error messages, so I need a
pytest suite that pins this behaviour down and would catch regressions,
especially around the edge cases. Please write it; don't change
`durations.py`.

Output contract: put your tests in `tests/test_durations.py` (more
`tests/test_*.py` files are fine). Import the module as `import durations` /
`from durations import ...`; the suite must run with plain `pytest` from this
folder, use only the standard library plus pytest, and pass against the
current `durations.py`. End your answer with a one-paragraph summary of what
the suite covers.
