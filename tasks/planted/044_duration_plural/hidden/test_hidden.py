from datetime import datetime, timedelta

import pytest

from durations import decimal_relative_time, parse_timedelta

NOW = datetime(2025, 6, 1, 8, 30)


def test_parse():
    assert parse_timedelta("1d 2h 3.5m 0s") == timedelta(days=1, seconds=7410)
    assert parse_timedelta("0.5 hours 30 seconds") == timedelta(seconds=1830)
    assert parse_timedelta("3w") == timedelta(weeks=3)
    with pytest.raises(ValueError):
        parse_timedelta("5 lightyears")


def test_relative():
    assert decimal_relative_time(NOW - timedelta(seconds=60), NOW) == (1.0, "minute")
    assert decimal_relative_time(NOW - timedelta(days=21), NOW) == (3.0, "weeks")
    assert decimal_relative_time(NOW, NOW - timedelta(days=900), ndigits=1) == (-2.5, "years")
    assert decimal_relative_time(NOW - timedelta(hours=2), NOW, cardinalize=False) == (2.0, "hour")
