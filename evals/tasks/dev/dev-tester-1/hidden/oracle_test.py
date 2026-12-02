import pytest

from money import apply_percent, format_amount, parse_amount, split


def test_parse():
    assert parse_amount("12") == 1200
    assert parse_amount("12.5") == 1250
    assert parse_amount("12.50") == 1250
    assert parse_amount("-3.07") == -307
    assert parse_amount("1,234.56") == 123456
    for bad in ["", "  ", "1.234", ".5", "abc", "1.2x"]:
        with pytest.raises(ValueError):
            parse_amount(bad)


def test_split():
    assert split(100, 3) == [34, 33, 33]
    assert split(0, 2) == [0, 0]
    with pytest.raises(ValueError):
        split(10, 0)
    with pytest.raises(ValueError):
        split(-1, 2)


def test_format():
    assert format_amount(123456) == "1,234.56"
    assert format_amount(-5) == "-0.05"
    assert format_amount(105) == "1.05"


def test_percent():
    assert apply_percent(1000, 12.5) == 125
    assert apply_percent(5, 50) == 3
    assert apply_percent(-5, 50) == -3
