"""Parse and format human-readable durations such as "1h 30m".

Used by the job scheduler's config loader and by the CLI's status output.
"""

import re
from typing import List, Optional, Tuple

UNITS: List[Tuple[str, int]] = [
    ("w", 7 * 24 * 3600),
    ("d", 24 * 3600),
    ("h", 3600),
    ("m", 60),
    ("s", 1),
]
_SECONDS = dict(UNITS)
_ORDER = {name: i for i, (name, _) in enumerate(UNITS)}
_COMPONENT = re.compile(r"\s*(\d+)\s*([a-z])\s*")


def parse_duration(text: str) -> int:
    """Return the number of seconds in `text`.

    Grammar: one or more components "<digits><unit>", unit one of w d h m s
    (case-insensitive), optional whitespace anywhere between tokens. Units
    must appear in strictly decreasing order of size, each at most once.
    """
    if not isinstance(text, str):
        raise TypeError("duration must be a string")
    s = text.lower()
    if not s.strip():
        raise ValueError("empty duration")
    pos = 0
    total = 0
    last_rank = -1
    while pos < len(s):
        m = _COMPONENT.match(s, pos)
        if m is None or m.end() == pos:
            raise ValueError(f"cannot parse duration {text!r} at position {pos}")
        value, unit = int(m.group(1)), m.group(2)
        if unit not in _SECONDS:
            raise ValueError(f"unknown unit {unit!r}")
        rank = _ORDER[unit]
        if rank <= last_rank:
            raise ValueError(f"unit {unit!r} out of order or repeated")
        last_rank = rank
        total += value * _SECONDS[unit]
        pos = m.end()
    return total


def _split(seconds: int) -> List[int]:
    parts = []
    for _, size in UNITS:
        parts.append(seconds // size)
        seconds %= size
    return parts


def format_duration(seconds: int, max_units: Optional[int] = None) -> str:
    """Format `seconds` like "1w 2d 3h 4m 5s", omitting zero components.

    0 formats as "0s". With `max_units`, the output is limited to the
    `max_units` consecutive units starting at the largest non-zero one; the
    smallest kept unit is rounded half-up from the remainder, and any carry
    propagates upwards (so 59m 59s with max_units=1 becomes "1h").
    """
    if isinstance(seconds, bool) or not isinstance(seconds, int):
        raise TypeError("seconds must be an int")
    if seconds < 0:
        raise ValueError("negative duration")
    if max_units is not None and max_units < 1:
        raise ValueError("max_units must be >= 1")
    if seconds == 0 and max_units is not None:
        return "0s"

    parts = _split(seconds)
    if max_units is not None:
        first = next(i for i, p in enumerate(parts) if p)
        last = min(first + max_units - 1, len(UNITS) - 1)
        if last < len(UNITS) - 1:
            remainder = sum(p * UNITS[i][1] for i, p in enumerate(parts) if i > last)
            parts[last + 1:] = [0] * (len(UNITS) - 1 - last)
            if remainder * 2 >= UNITS[last][1]:
                parts[last] += 1
                i = last
                while i > 0 and parts[i] * UNITS[i][1] >= UNITS[i - 1][1]:
                    parts[i] -= UNITS[i - 1][1] // UNITS[i][1]
                    parts[i - 1] += 1
                    i -= 1

    return " ".join(f"{p}{UNITS[i][0]}" for i, p in enumerate(parts) if p)
