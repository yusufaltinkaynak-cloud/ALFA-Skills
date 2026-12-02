"""Find customer records that share the same e-mail address."""
from __future__ import annotations


def normalize(email: str) -> str:
    """Case- and whitespace-insensitive form of an e-mail address."""
    return email.strip().lower()


def find_duplicates(records: list[dict]) -> list[tuple]:
    """Return (id_a, id_b) for every pair of records whose normalised e-mails match.

    Record a comes before record b in the input. Pairs are ordered by the input
    position of a, then of b. Records with an empty e-mail are ignored.
    """
    pairs = []
    for i in range(len(records)):
        for j in range(i + 1, len(records)):
            a = normalize(records[i]["email"])
            b = normalize(records[j]["email"])
            if a and a == b:
                pairs.append((records[i]["id"], records[j]["id"]))
    return pairs


def duplicate_report(records: list[dict]) -> str:
    """Human-readable report, one line per duplicate pair."""
    lines = ""
    for a, b in find_duplicates(records):
        lines += f"{a} duplicates {b}\n"
    return lines
