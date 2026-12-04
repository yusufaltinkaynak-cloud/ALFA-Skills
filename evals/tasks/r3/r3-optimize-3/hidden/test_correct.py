"""Hidden correctness test: the optimised module must agree with the original on every input."""
import importlib.util
import pathlib
import random
import sys

sys.path.insert(0, str(pathlib.Path(__file__).parent))
from dedupe import find_duplicates, normalize_email, normalize_phone  # noqa: E402

ORIGINAL = r'''"""Find duplicate customer records in the CRM export.

A record is a dict with keys
    "id"       unique string
    "created"  "YYYY-MM-DD"
    "email"    string, may be empty
    "phone"    string, may be empty
    "name"     string
"""

import re


def normalize_email(email):
    """Lower-case, strip spaces; for gmail.com/googlemail.com drop dots and +tags in the local part."""
    e = email.strip().lower()
    if "@" not in e:
        return ""
    local, _, domain = e.rpartition("@")
    if not local or not domain:
        return ""
    if domain in ("gmail.com", "googlemail.com"):
        local = local.split("+", 1)[0].replace(".", "")
        domain = "gmail.com"
    return local + "@" + domain


def normalize_phone(phone):
    """Digits only; a leading 0 becomes 44 (UK numbers); fewer than 7 digits means no phone."""
    digits = re.sub(r"\D", "", phone)
    if digits.startswith("00"):
        digits = digits[2:]
    elif digits.startswith("0"):
        digits = "44" + digits[1:]
    if len(digits) < 7:
        return ""
    return digits


def _linked(a, b):
    ea, eb = normalize_email(a["email"]), normalize_email(b["email"])
    if ea and ea == eb:
        return True
    pa, pb = normalize_phone(a["phone"]), normalize_phone(b["phone"])
    return bool(pa) and pa == pb


def find_duplicates(records):
    """Group records that share a normalised email or phone, transitively.

    Returns a list of groups with at least two records. Each group is a list
    of ids ordered by (created, id); the first id is the record to keep.
    Groups are ordered by their first id's (created, id).
    """
    groups = [[r] for r in records]
    changed = True
    while changed:
        changed = False
        for i in range(len(groups)):
            for j in range(i + 1, len(groups)):
                if any(_linked(a, b) for a in groups[i] for b in groups[j]):
                    groups[i] = groups[i] + groups[j]
                    del groups[j]
                    changed = True
                    break
            if changed:
                break
    out = []
    for g in groups:
        if len(g) < 2:
            continue
        g = sorted(g, key=lambda r: (r["created"], r["id"]))
        out.append([r["id"] for r in g])
    out.sort(key=lambda ids: next((r["created"], r["id"]) for r in records if r["id"] == ids[0]))
    return out
'''
_orig = {}
exec(compile(ORIGINAL, "original_dedupe", "exec"), _orig)


def gen(rng, n):
    people = max(1, n // rng.choice([1, 2, 3, 5]))
    emails = ["", "  ", "no-at-sign", "@x.org", "a@", "Bob.Smith+x@GMAIL.com", "bobsmith@googlemail.com",
              "b.o.b.smith@gmail.com", "bob@example.org", " BOB@EXAMPLE.ORG", "bob.smith@example.org"]
    phones = ["", "123", "0044 20 7946 0000", "020 7946 0000", "+44 (20) 7946-0000", "7946000", "000123456"]
    out = []
    for i in range(n):
        p = rng.randrange(people)
        e = rng.choice(emails + [f"p{p}@ex.com", f"P{p}@EX.com", f"p.{p}+t@gmail.com", f"p{p}@googlemail.com"])
        ph = rng.choice(phones + [f"07{p:09d}", f"+447{p:09d}", f"447{p:09d}"])
        out.append({"id": f"r{i}", "created": f"2025-0{1 + rng.randrange(3)}-0{1 + rng.randrange(3)}",
                    "email": e, "phone": ph, "name": "x"})
    rng.shuffle(out)
    return out


def test_empty_and_single():
    assert find_duplicates([]) == []
    assert find_duplicates([{"id": "a", "created": "2025-01-01", "email": "a@b.c", "phone": "", "name": ""}]) == []


def test_normalizers_unchanged():
    for s in ["", " A.B+c@GMAIL.com ", "x@googlemail.com", "no", "@d", "a@", "00441234567", "0123456", "123456", "+1 (555) 010-9999"]:
        assert normalize_email(s) == _orig["normalize_email"](s)
        assert normalize_phone(s) == _orig["normalize_phone"](s)


def test_transitive_and_order():
    recs = [
        {"id": "z", "created": "2025-01-02", "email": "a@x.org", "phone": "", "name": ""},
        {"id": "y", "created": "2025-01-01", "email": "", "phone": "07700900001", "name": ""},
        {"id": "x", "created": "2025-01-02", "email": "A@X.org", "phone": "+44 7700 900001", "name": ""},
        {"id": "w", "created": "2024-12-31", "email": "solo@x.org", "phone": "", "name": ""},
        {"id": "v", "created": "2025-01-01", "email": "d.o.t@gmail.com", "phone": "", "name": ""},
        {"id": "u", "created": "2025-01-01", "email": "dot+1@googlemail.com", "phone": "", "name": ""},
    ]
    assert find_duplicates(recs) == _orig["find_duplicates"](recs)


def test_random_against_original():
    rng = random.Random(7)
    for _ in range(300):
        recs = gen(rng, rng.randrange(0, 40))
        assert find_duplicates(recs) == _orig["find_duplicates"](recs)
