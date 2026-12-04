# Configuration version 2
upgrade(config) returns an independent deep copy in v2 format, never mutating
its input, even on failure. Missing version means v1. Only versions 1 and 2 are
supported; reject others with ValueError. Explicit version 2 is copied unchanged.
For v1: move timeout_seconds to http.timeout_ms, multiplying by 1000 exactly
using decimal arithmetic and ROUND_HALF_UP to an integer; accept nonnegative
finite numbers or numeric strings, reject booleans and invalid values with
ValueError. If http already contains timeout_ms, preserve it (including 0 or
None) and ignore the legacy timeout. If neither exists, default timeout_ms=30000.
Move retries to http.retries unless that key already exists; preserve falsey
values. If neither exists, default retries=3. Existing http must be a dict;
otherwise ValueError. Remove legacy timeout_seconds/retries, set version=2,
and retain every other field (including nested extensions). No network/files.
