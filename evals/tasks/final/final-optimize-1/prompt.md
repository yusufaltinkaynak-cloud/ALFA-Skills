The nightly job that builds our API usage report has gone from a few seconds
to over an hour now that the gateway logs got bigger, and the culprit is
`summarize()` in `access_report.py` (in this folder). Please make it a lot
faster.

The output must stay byte-for-byte identical for every input, including the
edge cases (malformed lines, the `since` filter, ordering of rows, rounding of
the error rate, the percentile definition). Other code imports
`access_report.summarize` and `access_report.HEADER`, so keep those names and
the function signature. Standard library only.

Output contract: edit `access_report.py` in place (don't rename or move it).
End your answer with a short summary of what you changed and roughly what
speed-up you measured.
