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
| cache-v2 | 2026-12 | 3 | 11.0 % | faster |
| lazy-import | 2026-12 | 3 | 6.5 % | no clear difference |
| pool-size | 2026-12 | 3 | 3.1 % | no clear difference |
| orjson | 2026-12 | 2 | 14.6 % | not enough runs |
| regex-precompile | 2026-12 | 3 | -6.0 % | slower |

## License

MIT
