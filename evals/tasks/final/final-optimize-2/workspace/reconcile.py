"""Match bank statement lines against ledger entries.

A transaction is a dict with keys
    "id"     unique string within its list
    "date"   "YYYY-MM-DD"
    "amount" decimal string, e.g. "-120.50" (compared as Decimal, so "5.0"
             and "5.00" are the same amount)
    "ref"    free text (not used for matching)
"""

from datetime import datetime
from decimal import Decimal


def _day(text):
    return datetime.strptime(text, "%Y-%m-%d").date()


def reconcile(bank, ledger, window_days=3):
    """Greedy one-to-one matching of bank lines to ledger entries.

    Bank lines are processed in the order given. For each one, the candidate
    ledger entries are those not yet matched, with exactly the same amount and
    a date at most `window_days` days away (either direction). The candidate
    with the smallest date distance wins; ties go to the entry that comes
    first in `ledger`.

    Returns a dict:
        "matched":          [(bank_id, ledger_id), ...] in bank order
        "unmatched_bank":   [bank_id, ...] in bank order
        "unmatched_ledger": [ledger_id, ...] in ledger order
    """
    matched = []
    unmatched_bank = []
    used = []

    for b in bank:
        b_amount = Decimal(b["amount"])
        b_day = _day(b["date"])
        best = None
        best_gap = None
        for entry in ledger:
            if entry["id"] in used:
                continue
            if Decimal(entry["amount"]) != b_amount:
                continue
            gap = abs((_day(entry["date"]) - b_day).days)
            if gap > window_days:
                continue
            if best is None or gap < best_gap:
                best = entry
                best_gap = gap
        if best is None:
            unmatched_bank.append(b["id"])
        else:
            used.append(best["id"])
            matched.append((b["id"], best["id"]))

    unmatched_ledger = []
    for entry in ledger:
        if entry["id"] not in used:
            unmatched_ledger.append(entry["id"])

    return {"matched": matched, "unmatched_bank": unmatched_bank, "unmatched_ledger": unmatched_ledger}
