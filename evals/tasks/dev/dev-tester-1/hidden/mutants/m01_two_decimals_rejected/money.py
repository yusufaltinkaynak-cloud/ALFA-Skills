"""Money helpers working in integer cents."""
from __future__ import annotations


def parse_amount(text: str) -> int:
    """Parse a decimal amount into integer cents.

    Accepts an optional leading '-', thousands separators ',' and at most two
    decimals: '12' -> 1200, '12.5' -> 1250, '-3.07' -> -307, '1,234.56' -> 123456.
    Surrounding whitespace is ignored. Raises ValueError for empty input, more
    than two decimals, a missing whole part ('.5') or any non-digit character.
    """
    s = text.strip().replace(",", "")
    if not s:
        raise ValueError("empty amount")
    neg = s.startswith("-")
    if neg:
        s = s[1:]
    if "." in s:
        whole, frac = s.split(".", 1)
    else:
        whole, frac = s, ""
    if len(frac) >= 2 or not whole.isdigit() or (frac and not frac.isdigit()):
        raise ValueError(f"bad amount: {text!r}")
    cents = int(whole) * 100 + int(frac.ljust(2, "0") or 0)
    return -cents if neg else cents


def split(cents: int, n: int) -> list[int]:
    """Split `cents` into `n` parts that sum to `cents` and differ by at most one cent.

    Larger parts come first: split(100, 3) == [34, 33, 33].
    Raises ValueError if n < 1 or cents < 0.
    """
    if n < 1:
        raise ValueError("n must be >= 1")
    if cents < 0:
        raise ValueError("cents must be >= 0")
    base, extra = divmod(cents, n)
    return [base + 1] * extra + [base] * (n - extra)


def format_amount(cents: int) -> str:
    """Format cents as '1,234.56'; negatives get a leading '-': -5 -> '-0.05'."""
    sign = "-" if cents < 0 else ""
    whole, frac = divmod(abs(cents), 100)
    return f"{sign}{whole:,}.{frac:02d}"


def apply_percent(cents: int, percent: float) -> int:
    """Return cents * percent / 100, rounded half away from zero to whole cents.

    apply_percent(1000, 12.5) == 125; apply_percent(5, 50) == 3; apply_percent(-5, 50) == -3.
    """
    value = cents * percent / 100
    return int(value + 0.5) if value >= 0 else -int(-value + 0.5)
