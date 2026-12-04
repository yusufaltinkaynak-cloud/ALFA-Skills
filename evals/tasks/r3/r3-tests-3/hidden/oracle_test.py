"""Oracle suite used only to prove every mutant is killable (not shown to agents)."""
from datetime import date as D
import pytest
from bizdays import add_business_days as add, business_days_between as btw, due_date, is_business_day

FRI, SAT, SUN, MON = D(2026, 12, 4), D(2026, 12, 5), D(2026, 12, 6), D(2026, 12, 7)
XMAS = D(2026, 12, 25)  # Friday


def test_weekend(): assert not is_business_day(SAT) and not is_business_day(SUN) and is_business_day(FRI)
def test_bool(): pytest.raises(TypeError, add, FRI, True)
def test_zero_weekend(): assert add(SAT, 0) == MON
def test_forward(): assert add(FRI, 1) == MON
def test_backward(): assert add(MON, -1) == FRI
def test_holiday_add(): assert add(D(2026, 12, 24), 1, [XMAS]) == D(2026, 12, 28)
def test_between(): assert btw(FRI, MON) == 1 and btw(FRI, FRI) == 0 and btw(MON, D(2026, 12, 11)) == 4
def test_between_half_open(): assert btw(FRI, SAT) == 0 and btw(SUN, MON) == 1
def test_between_neg(): assert btw(MON, FRI) == -1
def test_due_zero(): assert due_date(SAT, 0) == MON
def test_due_holiday(): assert due_date(D(2026, 12, 15), 10, [XMAS]) == D(2026, 12, 28)
