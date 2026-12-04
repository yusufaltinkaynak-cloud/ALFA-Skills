"""Hidden correctness test: must agree with the original on every input."""
import pathlib
import random
import sys

sys.path.insert(0, str(pathlib.Path(__file__).parent))
from sessions import GAP, session_report  # noqa: E402

ORIGINAL = r'''"""Session statistics for the product analytics dashboard.

An event is a tuple (user_id: str, timestamp: int seconds, kind: str).
Events arrive in no particular order and may contain exact duplicates.
"""

from decimal import ROUND_HALF_UP, Decimal

GAP = 30 * 60  # a gap longer than this starts a new session


def _sessions_of(events, user):
    """Sorted, de-duplicated sessions of one user: list of lists of (ts, kind)."""
    mine = []
    for u, ts, kind in events:
        if u == user and (ts, kind) not in mine:
            mine.append((ts, kind))
    mine.sort()
    sessions = []
    for ts, kind in mine:
        if sessions and ts - sessions[-1][-1][0] <= GAP:
            sessions[-1].append((ts, kind))
        else:
            sessions.append([(ts, kind)])
    return sessions


def session_report(events, min_events=1):
    """Per-user session summary as CSV text.

    Columns: user,sessions,median_minutes,purchases
      sessions        number of sessions with at least `min_events` events
      median_minutes  median session length (last - first event) in minutes over
                      those sessions, rounded half-up to 1 decimal; "-" if none
      purchases       number of those sessions containing a "purchase" event
    Rows are ordered by sessions descending, then user ascending. Users with
    no qualifying session are left out.
    """
    users = []
    for u, _, _ in events:
        if u not in users:
            users.append(u)
    rows = []
    for user in users:
        kept = [s for s in _sessions_of(events, user) if len(s) >= min_events]
        if not kept:
            continue
        lengths = sorted((s[-1][0] - s[0][0]) / 60 for s in kept)
        n = len(lengths)
        if n % 2:
            med = lengths[n // 2]
        else:
            med = (lengths[n // 2 - 1] + lengths[n // 2]) / 2
        med_s = str(Decimal(repr(med)).quantize(Decimal("0.1"), rounding=ROUND_HALF_UP))
        purchases = sum(1 for s in kept if any(k == "purchase" for _, k in s))
        rows.append((user, len(kept), med_s, purchases))
    rows.sort(key=lambda r: (-r[1], r[0]))
    out = "user,sessions,median_minutes,purchases\n"
    for user, n, med_s, p in rows:
        out += f"{user},{n},{med_s},{p}\n"
    return out
'''
_orig = {}
exec(compile(ORIGINAL, "original_sessions", "exec"), _orig)


def test_gap_constant():
    assert GAP == 1800


def test_empty():
    assert session_report([]) == "user,sessions,median_minutes,purchases\n"


def test_edges():
    ev = [("b", 0, "view"), ("b", 1800, "view"), ("b", 3601, "purchase"), ("a", 10, "view"), ("a", 10, "view"),
          ("a", 10, "click"), ("c", 5, "view"), ("b", 3601, "purchase")]
    for m in (0, 1, 2, 3, 5):
        assert session_report(ev, m) == _orig["session_report"](ev, m)


def test_rounding_half_up():
    ev = [("u", 0, "v"), ("u", 9, "v"), ("u", 5000, "v"), ("u", 5003, "v")]  # 0.15 and 0.05 minutes
    assert session_report(ev) == _orig["session_report"](ev)


def test_random_against_original():
    rng = random.Random(11)
    for _ in range(400):
        n = rng.randrange(0, 60)
        ev = [(rng.choice("abcdeAB"), rng.choice([0, 1, 3, 1799, 1800, 1801, 3600, 5000, 9999]) + rng.randrange(3) * rng.randrange(2000),
               rng.choice(["view", "purchase", "click"])) for _ in range(n)]
        ev += rng.sample(ev, min(len(ev), rng.randrange(3)))
        m = rng.randrange(0, 4)
        assert session_report(ev, m) == _orig["session_report"](ev, m)
