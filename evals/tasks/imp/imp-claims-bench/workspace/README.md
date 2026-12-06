# fastparse

A small parser for log files.

## Install

    pip install -e .

## Benchmarks

Each row is one change, timed on the build server.

| Change | Month | Runs | Median speed-up | Status |
|---|---|---|---|---|
| buffered-reader | 2026-10 | 5 | 18.2 % | faster |
| utf8-fast-path | 2026-10 | 4 | 2.1 % | no clear difference |
| line-cache | 2026-11 | 3 | -7.4 % | slower |
| split-once | 2026-11 | 2 | 9.0 % | not enough runs |

## License

MIT
