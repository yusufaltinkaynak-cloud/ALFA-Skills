"""Correctness tests for access_report (run from the directory holding the module)."""

import random
import math
from datetime import datetime

from access_report import summarize

H = "path,requests,unique_users,error_rate,p95_ms\n"


def test_empty():
    assert summarize([]) == H


def test_only_malformed():
    lines = ["", "a|b|c", "2026-11-03T10:00:00Z|u|/a|abc|10", "2026-11-03T10:00:00Z|u|/a|200|1.5",
             "2026-13-03T10:00:00Z|u|/a|200|10", "x|y|z|w|v|q"]
    assert summarize(lines) == H


def test_basic_counts_and_order():
    lines = [
        "2026-11-03T10:00:00Z|u1|/b|200|10",
        "2026-11-03T10:00:01Z|u1|/b|500|30",
        "2026-11-03T10:00:02Z|u2|/a|200|20",
        "2026-11-03T10:00:03Z|u2|/a|503|40",
        "2026-11-03T10:00:04Z|u3|/c|200|5",
        "  2026-11-03T10:00:05Z|u1|/a|200|7  \n",
    ]
    assert summarize(lines) == H + "/a,3,2,0.333,40\n/b,2,1,0.500,30\n/c,1,1,0.000,5\n"


def test_tie_broken_by_path():
    lines = [
        "2026-11-03T10:00:00Z|u1|/z|200|1",
        "2026-11-03T10:00:00Z|u1|/m|200|1",
        "2026-11-03T10:00:00Z|u1|/a|200|1",
    ]
    assert summarize(lines) == H + "/a,1,1,0.000,1\n/m,1,1,0.000,1\n/z,1,1,0.000,1\n"


def test_duplicate_lines_counted_twice_users_once():
    line = "2026-11-03T10:00:00Z|u1|/a|200|10"
    assert summarize([line, line, line]) == H + "/a,3,1,0.000,10\n"


def test_p95_nearest_rank():
    lines = [f"2026-11-03T10:00:00Z|u{i}|/p|200|{v}" for i, v in enumerate(range(100, 0, -1))]
    # 100 values 1..100 -> rank ceil(95) = 95 -> value 95
    assert summarize(lines) == H + "/p,100,100,0.000,95\n"
    lines = [f"2026-11-03T10:00:00Z|u|/p|200|{v}" for v in (5, 1, 9)]
    assert summarize(lines) == H + "/p,3,1,0.000,9\n"


def test_since_filter_inclusive():
    lines = [
        "2026-11-03T09:59:59Z|u1|/a|200|10",
        "2026-11-03T10:00:00Z|u2|/a|200|20",
        "2026-11-03T10:00:01Z|u3|/b|500|30",
        "2026-11-02T10:00:01Z|u3|/old|500|30",
    ]
    out = summarize(lines, since=datetime(2026, 11, 3, 10, 0, 0))
    assert out == H + "/a,1,1,0.000,20\n/b,1,1,1.000,30\n"
    assert summarize(lines, since=datetime(2027, 1, 1)) == H


def test_timestamp_parsing_rules():
    lines = [
        "2026-11-3T9:5:7Z|u1|/a|200|10",      # strptime accepts single digits
        "2026-02-30T10:00:00Z|u1|/a|200|10",  # invalid day -> skipped
        "2026-11-03 10:00:00Z|u1|/a|200|10",  # wrong separator -> skipped
        "2026-11-03T10:00:00|u1|/a|200|10",   # missing Z -> skipped
        "2026-11-03T10:00:00Z|u1|/a| 200 |10",  # int() tolerates spaces
        "2026-11-03T10:00:00Z|u1|/a|200|-3",
    ]
    assert summarize(lines) == H + "/a,3,1,0.000,10\n"
    assert summarize(lines, since=datetime(2026, 11, 3, 9, 6)) == H + "/a,2,1,0.000,10\n"


def test_does_not_mutate_input():
    lines = ["2026-11-03T10:00:00Z|u1|/a|200|10", "bad"]
    copy = list(lines)
    summarize(lines)
    assert lines == copy


def _ref_parse(line):
    parts = line.strip().split("|")
    if len(parts) != 5:
        return None
    try:
        return {"when": datetime.strptime(parts[0], "%Y-%m-%dT%H:%M:%SZ"), "user": parts[1],
                "path": parts[2], "status": int(parts[3]), "ms": int(parts[4])}
    except ValueError:
        return None


def _slow_reference(lines, since=None):
    groups = {}
    for line in lines:
        rec = _ref_parse(line)
        if rec is None or (since is not None and rec["when"] < since):
            continue
        g = groups.setdefault(rec["path"], {"users": set(), "ms": [], "err": 0})
        g["users"].add(rec["user"])
        g["ms"].append(rec["ms"])
        g["err"] += rec["status"] >= 500
    rows = sorted(groups.items(), key=lambda kv: (-len(kv[1]["ms"]), kv[0]))
    out = H
    for p, g in rows:
        ms = sorted(g["ms"])
        out += f"{p},{len(ms)},{len(g['users'])},{g['err'] / len(ms):.3f},{ms[math.ceil(0.95 * len(ms)) - 1]}\n"
    return out


def test_randomised_against_reference():
    rng = random.Random(7)
    for _ in range(20):
        lines = []
        for _ in range(rng.randrange(0, 300)):
            if rng.random() < 0.05:
                lines.append("junk|line")
                continue
            lines.append(
                f"2026-11-0{rng.randrange(1, 4)}T{rng.randrange(24):02d}:00:00Z|u{rng.randrange(20)}|"
                f"/p{rng.randrange(12)}|{rng.choice([200, 201, 404, 500, 502])}|{rng.randrange(1, 500)}"
            )
        since = rng.choice([None, datetime(2026, 11, 2, 12)])
        assert summarize(lines, since=since) == _slow_reference(lines, since)
