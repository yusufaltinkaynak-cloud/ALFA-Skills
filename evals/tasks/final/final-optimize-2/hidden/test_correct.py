"""Correctness tests for reconcile (run from the directory holding the module)."""

import random
from datetime import date, datetime, timedelta
from decimal import Decimal

import pytest

from reconcile import reconcile


def t(id_, day, amount, ref=""):
    return {"id": id_, "date": day, "amount": amount, "ref": ref}


def test_empty_inputs():
    assert reconcile([], []) == {"matched": [], "unmatched_bank": [], "unmatched_ledger": []}
    assert reconcile([t("b1", "2026-01-01", "1")], []) == {
        "matched": [], "unmatched_bank": ["b1"], "unmatched_ledger": []}
    assert reconcile([], [t("l1", "2026-01-01", "1")]) == {
        "matched": [], "unmatched_bank": [], "unmatched_ledger": ["l1"]}


def test_amount_compared_as_decimal():
    r = reconcile([t("b1", "2026-01-05", "5.0")], [t("l1", "2026-01-05", "5.00")])
    assert r["matched"] == [("b1", "l1")]
    r = reconcile([t("b1", "2026-01-05", "-5.00")], [t("l1", "2026-01-05", "5.00")])
    assert r["matched"] == []


def test_window_inclusive_both_directions_and_month_boundary():
    bank = [t("b1", "2026-03-01", "10"), t("b2", "2026-03-01", "20"), t("b3", "2026-03-01", "30")]
    ledger = [t("l1", "2026-02-26", "10"), t("l2", "2026-03-04", "20"), t("l3", "2026-02-25", "30")]
    r = reconcile(bank, ledger)
    assert r["matched"] == [("b1", "l1"), ("b2", "l2")]
    assert r["unmatched_bank"] == ["b3"]
    assert r["unmatched_ledger"] == ["l3"]
    r = reconcile(bank, ledger, window_days=4)
    assert r["matched"] == [("b1", "l1"), ("b2", "l2"), ("b3", "l3")]
    r = reconcile(bank, ledger, window_days=0)
    assert r["matched"] == []


def test_closest_date_wins_and_ties_go_to_ledger_order():
    bank = [t("b1", "2026-05-10", "99.99")]
    ledger = [t("l1", "2026-05-12", "99.99"), t("l2", "2026-05-09", "99.99"), t("l3", "2026-05-11", "99.99")]
    assert reconcile(bank, ledger)["matched"] == [("b1", "l2")]
    ledger = [t("l1", "2026-05-12", "99.99"), t("l2", "2026-05-08", "99.99")]
    assert reconcile(bank, ledger)["matched"] == [("b1", "l1")]


def test_greedy_in_bank_order_with_duplicates():
    bank = [t("b1", "2026-05-10", "50"), t("b2", "2026-05-10", "50"), t("b3", "2026-05-10", "50")]
    ledger = [t("l1", "2026-05-12", "50"), t("l2", "2026-05-10", "50")]
    r = reconcile(bank, ledger)
    assert r["matched"] == [("b1", "l2"), ("b2", "l1")]
    assert r["unmatched_bank"] == ["b3"]
    assert r["unmatched_ledger"] == []


def test_greedy_is_not_optimal_matching():
    # b1 takes l1 (closer) even though that leaves b2 unmatched.
    bank = [t("b1", "2026-05-10", "7"), t("b2", "2026-05-13", "7")]
    ledger = [t("l1", "2026-05-10", "7"), t("l2", "2026-05-06", "7")]
    r = reconcile(bank, ledger)
    assert r["matched"] == [("b1", "l1")]
    assert r["unmatched_bank"] == ["b2"]
    assert r["unmatched_ledger"] == ["l2"]


def test_unmatched_ledger_keeps_ledger_order():
    ledger = [t(f"l{i}", "2026-01-01", str(i)) for i in range(10, 0, -1)]
    bank = [t("b", "2026-01-02", "5")]
    r = reconcile(bank, ledger)
    assert r["matched"] == [("b", "l5")]
    assert r["unmatched_ledger"] == [f"l{i}" for i in range(10, 0, -1) if i != 5]


def test_invalid_date_raises():
    with pytest.raises(ValueError):
        reconcile([t("b1", "2026-02-30", "1")], [t("l1", "2026-02-27", "1")])


def test_inputs_not_mutated():
    bank = [t("b1", "2026-01-01", "1.0")]
    ledger = [t("l1", "2026-01-02", "1")]
    snap = (repr(bank), repr(ledger))
    reconcile(bank, ledger)
    assert (repr(bank), repr(ledger)) == snap


def _reference(bank, ledger, window_days=3):
    used = set()
    matched, ub = [], []
    for b in bank:
        ba, bd = Decimal(b["amount"]), datetime.strptime(b["date"], "%Y-%m-%d").date()
        best = None
        for i, e in enumerate(ledger):
            if i in used or Decimal(e["amount"]) != ba:
                continue
            gap = abs((datetime.strptime(e["date"], "%Y-%m-%d").date() - bd).days)
            if gap <= window_days and (best is None or gap < best[0]):
                best = (gap, i)
        if best is None:
            ub.append(b["id"])
        else:
            used.add(best[1])
            matched.append((b["id"], ledger[best[1]]["id"]))
    return {"matched": matched, "unmatched_bank": ub,
            "unmatched_ledger": [e["id"] for i, e in enumerate(ledger) if i not in used]}


def test_randomised_against_reference():
    rng = random.Random(11)
    base = date(2026, 2, 20)
    for _ in range(40):
        amounts = [f"{rng.choice([-1, 1]) * rng.randrange(1, 30)}.{rng.choice(['0', '00', '50'])}" for _ in range(8)]
        def mk(prefix, n):
            return [t(f"{prefix}{i}", (base + timedelta(days=rng.randrange(20))).isoformat(), rng.choice(amounts))
                    for i in range(n)]
        bank, ledger = mk("b", rng.randrange(0, 40)), mk("l", rng.randrange(0, 40))
        w = rng.choice([0, 1, 3, 7])
        assert reconcile(bank, ledger, window_days=w) == _reference(bank, ledger, w)
