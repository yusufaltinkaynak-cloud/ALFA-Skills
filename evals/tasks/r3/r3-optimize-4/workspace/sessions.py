"""Session statistics for the product analytics dashboard.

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
