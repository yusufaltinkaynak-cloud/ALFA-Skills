"""Find duplicate customer records in the CRM export.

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
