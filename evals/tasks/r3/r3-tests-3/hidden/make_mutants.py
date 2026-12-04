"""Regenerates hidden/mutants/mNN/bizdays.py from hidden/reference/bizdays.py (subtle, realistic bugs)."""
import os
HERE = os.path.dirname(os.path.abspath(__file__))
ref = open(os.path.join(HERE, "reference", "bizdays.py"), encoding="utf-8").read()
MUTANTS = {
    "m01": ("return d.weekday() < 5 and d not in set(holidays)", "return d.weekday() < 6 and d not in set(holidays)"),  # Saturday is a business day
    "m02": ("    if isinstance(n, bool) or not isinstance(n, int):", "    if not isinstance(n, int):"),  # bool accepted
    "m03": ("        while not is_business_day(d, hol):\n            d += timedelta(days=1)\n        return d",
            "        return d"),  # n == 0 on a weekend returns the weekend day
    "m04": ("        while not is_business_day(d, hol):\n            d += timedelta(days=1)",
            "        while not is_business_day(d, hol):\n            d -= timedelta(days=1)"),  # n == 0 rolls backward
    "m05": ("    left = abs(n)\n    while left:\n        d += timedelta(days=step)\n        if is_business_day(d, hol):\n            left -= 1",
            "    left = abs(n)\n    while left:\n        if is_business_day(d, hol):\n            left -= 1\n        d += timedelta(days=step)"),  # counts the start day
    "m06": ("    step = 1 if n > 0 else -1", "    step = 1"),  # negative n moves forward
    "m07": ("    hol = set(holidays)\n    d = start", "    hol = set()\n    d = start"),  # holidays ignored when adding
    "m08": ("    while d < b:\n        d += timedelta(days=1)\n        if is_business_day(d, hol):\n            count += 1",
            "    while d < b:\n        if is_business_day(d, hol):\n            count += 1\n        d += timedelta(days=1)"),  # [a, b) instead of (a, b]
    "m09": ("        return -business_days_between(b, a, holidays)", "        return business_days_between(b, a, holidays)"),  # sign lost
    "m10": ("    if terms_days < 0:", "    if terms_days <= 0:"),  # 0 terms rejected
    "m11": ("    return add_business_days(invoice_date + timedelta(days=terms_days), 0, holidays)",
            "    return add_business_days(invoice_date + timedelta(days=terms_days), 0)"),  # due date ignores holidays
    "m12": ("    count = 0\n    d = a\n    while d < b:", "    count = 0\n    d = a\n    while d <= b:"),  # counts one past b
}
for name, (old, new) in MUTANTS.items():
    assert ref.count(old) == 1, name
    d = os.path.join(HERE, "mutants", name)
    os.makedirs(d, exist_ok=True)
    open(os.path.join(d, "bizdays.py"), "w", encoding="utf-8", newline="\n").write(ref.replace(old, new))
print("ok", len(MUTANTS))
