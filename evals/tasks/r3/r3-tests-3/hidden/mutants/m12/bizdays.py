"""Business-day arithmetic for invoice due dates and SLA clocks.

Weekends are Saturday and Sunday. `holidays` is any iterable of
`datetime.date`; holidays falling on a weekend have no extra effect.
"""

from datetime import date, timedelta


def is_business_day(d, holidays=()):
    """True if `d` is Monday-Friday and not in `holidays`."""
    if not isinstance(d, date):
        raise TypeError("d must be a date")
    return d.weekday() < 5 and d not in set(holidays)


def add_business_days(start, n, holidays=()):
    """Move `n` business days from `start`.

    * n > 0 moves forward, n < 0 moves backward; the start day itself is never
      counted, so add_business_days(friday, 1) is the next Monday.
    * n == 0 returns `start` unchanged if it is a business day, otherwise the
      next business day after it.
    * `n` must be an int (bool is rejected): TypeError otherwise.
    """
    if not isinstance(start, date):
        raise TypeError("start must be a date")
    if isinstance(n, bool) or not isinstance(n, int):
        raise TypeError("n must be an int")
    hol = set(holidays)
    d = start
    if n == 0:
        while not is_business_day(d, hol):
            d += timedelta(days=1)
        return d
    step = 1 if n > 0 else -1
    left = abs(n)
    while left:
        d += timedelta(days=step)
        if is_business_day(d, hol):
            left -= 1
    return d


def business_days_between(a, b, holidays=()):
    """Number of business days in the half-open interval (a, b] if a <= b.

    If a > b the result is the negative of business_days_between(b, a).
    business_days_between(d, d) == 0.
    """
    if not isinstance(a, date) or not isinstance(b, date):
        raise TypeError("a and b must be dates")
    if a > b:
        return -business_days_between(b, a, holidays)
    hol = set(holidays)
    count = 0
    d = a
    while d <= b:
        d += timedelta(days=1)
        if is_business_day(d, hol):
            count += 1
    return count


def due_date(invoice_date, terms_days, holidays=()):
    """Invoice due date: `terms_days` calendar days after `invoice_date`,
    then moved forward to the next business day if it falls on a weekend or
    holiday. terms_days must be >= 0 (ValueError otherwise)."""
    if terms_days < 0:
        raise ValueError("terms_days must be >= 0")
    return add_business_days(invoice_date + timedelta(days=terms_days), 0, holidays)
