"""Per-endpoint summary of API gateway access logs.

Each log line looks like

    2026-11-03T10:15:02Z|user42|/api/orders|200|123

(timestamp UTC | user id | path | HTTP status | latency in ms). Lines that do
not have exactly five fields, or whose timestamp, status or latency do not
parse, are ignored.
"""

import math
from datetime import datetime

HEADER = "path,requests,unique_users,error_rate,p95_ms\n"


def _parse(line):
    parts = line.strip().split("|")
    if len(parts) != 5:
        return None
    ts, user, path, status, ms = parts
    try:
        when = datetime.strptime(ts, "%Y-%m-%dT%H:%M:%SZ")
        status = int(status)
        ms = int(ms)
    except ValueError:
        return None
    return {"when": when, "user": user, "path": path, "status": status, "ms": ms}


def _p95(values):
    """Nearest-rank 95th percentile."""
    ordered = sorted(values)
    rank = math.ceil(0.95 * len(ordered))
    return ordered[rank - 1]


def summarize(lines, since=None):
    """Return a CSV report with one row per path.

    Columns: path, number of requests, number of distinct users, fraction of
    requests with status >= 500 (3 decimals), nearest-rank p95 latency.
    Rows are ordered by request count (descending), then path (ascending).
    If `since` (a naive UTC datetime) is given, only requests at or after it
    are counted.
    """
    paths = []
    for line in lines:
        rec = _parse(line)
        if rec is None:
            continue
        if since is not None and rec["when"] < since:
            continue
        if rec["path"] not in paths:
            paths.append(rec["path"])

    rows = []
    for path in paths:
        users = []
        latencies = []
        errors = 0
        for line in lines:
            rec = _parse(line)
            if rec is None or rec["path"] != path:
                continue
            if since is not None and rec["when"] < since:
                continue
            if rec["user"] not in users:
                users.append(rec["user"])
            latencies.append(rec["ms"])
            if rec["status"] >= 500:
                errors += 1
        rows.append((path, len(latencies), len(users), errors / len(latencies), _p95(latencies)))

    rows.sort(key=lambda r: (-r[1], r[0]))

    out = HEADER
    for path, count, n_users, error_rate, p95 in rows:
        out += f"{path},{count},{n_users},{error_rate:.3f},{p95}\n"
    return out
