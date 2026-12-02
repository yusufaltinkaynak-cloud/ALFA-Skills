"""Throwaway oracle: must pass on reference/ and fail on every mutant."""
import pytest

from durations import format_duration, parse_duration


@pytest.mark.parametrize("text,expected", [
    ("1h30m", 5400), (" 1 h 30 m ", 5400), ("1H 30M", 5400), ("0s", 0), ("2w", 1209600),
    ("1w 1d 1h 1m 1s", 694861), ("45s", 45), ("1d", 86400),
])
def test_parse_ok(text, expected):
    assert parse_duration(text) == expected


@pytest.mark.parametrize("text", ["", "   ", "30m 1h", "1h 1h", "1s1m", "1x", "90", "1.5h", "-1h", "+1h", "1h junk", "1h30"])
def test_parse_bad(text):
    with pytest.raises(ValueError):
        parse_duration(text)


def test_parse_type():
    with pytest.raises(TypeError):
        parse_duration(90)


@pytest.mark.parametrize("secs,mu,expected", [
    (0, None, "0s"), (5400, None, "1h 30m"), (90061, None, "1d 1h 1m 1s"), (604800, None, "1w"),
    (5400, 1, "2h"), (5399, 1, "1h"), (90, 1, "2m"), (89, 1, "1m"), (3599, 1, "1h"), (3601, 2, "1h"),
    (5430, 2, "1h 31m"), (604799, 1, "1w"), (59, 3, "59s"), (0, 1, "0s"), (90061, 2, "1d 1h"),
])
def test_format(secs, mu, expected):
    assert format_duration(secs, mu) == expected


@pytest.mark.parametrize("args,exc", [((-1,), ValueError), ((1.0,), TypeError), ((True,), TypeError), ((10, 0), ValueError)])
def test_format_errors(args, exc):
    with pytest.raises(exc):
        format_duration(*args)
