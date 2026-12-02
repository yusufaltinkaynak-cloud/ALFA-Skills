"""Throwaway oracle: must pass on reference/ and fail on every mutant."""
from decimal import Decimal as D

import pytest

from shipping import billable_weight, quote

SMALL = (10, 10, 10)


@pytest.mark.parametrize("w,dims,zone,sub,exp,expected", [
    (1, SMALL, "domestic", 10, False, D("4.90")),
    (0.3, SMALL, "domestic", 10, False, D("4.90")),
    (1.2, SMALL, "domestic", 10, False, D("5.70")),
    (1.5, SMALL, "domestic", 10, False, D("5.70")),
    (2, (50, 40, 30), "domestic", 10, False, D("22.50")),
    (30, SMALL, "domestic", 10, False, D("51.30")),
    (1, SMALL, "eu", 10, False, D("9.50")),
    (2.1, SMALL, "world", 10, False, D("28.60")),
    (1, SMALL, "domestic", 50, False, D("0.00")),
    (1, SMALL, "domestic", D("49.99"), False, D("4.90")),
    (1, SMALL, "eu", 500, False, D("9.50")),
    (1, SMALL, "domestic", 100, True, D("6.62")),
    (1, SMALL, "eu", 10, True, D("12.83")),
])
def test_quotes(w, dims, zone, sub, exp, expected):
    assert quote(w, dims, zone, sub, express=exp) == expected


def test_billable():
    assert billable_weight(1.2, SMALL) == D("1.5")
    assert billable_weight(2, (50, 40, 30)) == D("12")
    assert billable_weight(0.1, SMALL) == D("0.5")


@pytest.mark.parametrize("args", [
    (0, SMALL, "domestic", 10), (1, (0, 1, 1), "domestic", 10), (1, SMALL, "mars", 10),
    (1, SMALL, "domestic", -1), (30.1, SMALL, "domestic", 10), (31, SMALL, "domestic", 100),
])
def test_errors(args):
    with pytest.raises(ValueError):
        quote(*args)


def test_world_express_refused():
    with pytest.raises(ValueError):
        quote(1, SMALL, "world", 10, express=True)
