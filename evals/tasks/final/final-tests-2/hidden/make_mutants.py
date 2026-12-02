"""Regenerates hidden/mutants/mNN/durations.py from hidden/reference/durations.py."""
import os
HERE = os.path.dirname(os.path.abspath(__file__))
ref = open(os.path.join(HERE, "reference", "durations.py"), encoding="utf-8").read()
MUTANTS = {
    "m01": ("if rank <= last_rank:", "if rank == last_rank:"),  # out-of-order units accepted
    "m02": ("if rank <= last_rank:", "if rank < last_rank:"),  # repeated unit accepted
    "m03": ('    if not s.strip():\n        raise ValueError("empty duration")\n', ""),  # "" parses as 0
    "m04": ("s = text.lower()", "s = text"),  # upper-case units rejected
    "m05": ('    if seconds == 0:\n        return "0s"\n', '    if seconds == 0 and max_units is not None:\n        return "0s"\n'),  # 0 -> ""
    "m06": ("if remainder * 2 >= UNITS[last][1]:", "if remainder * 2 > UNITS[last][1]:"),  # exact half rounds down
    "m07": ("while i > 0 and parts[i] * UNITS[i][1] >= UNITS[i - 1][1]:", "while i > 0 and parts[i] * UNITS[i][1] > UNITS[i - 1][1]:"),  # no carry ("60m")
    "m08": ("last = min(first + max_units - 1, len(UNITS) - 1)", "last = min(first + max_units, len(UNITS) - 1)"),  # keeps one unit too many
}
for name, (old, new) in MUTANTS.items():
    assert ref.count(old) == 1, name
    d = os.path.join(HERE, "mutants", name)
    os.makedirs(d, exist_ok=True)
    open(os.path.join(d, "durations.py"), "w", encoding="utf-8", newline="\n").write(ref.replace(old, new))
print("ok", len(MUTANTS))
