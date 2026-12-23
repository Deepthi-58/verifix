from datetime import datetime, timedelta

from durations import decimal_relative_time, parse_timedelta

NOW = datetime(2026, 1, 15, 12, 0)


def test_parse():
    assert parse_timedelta("2 weeks 1 day") == timedelta(days=15)
    assert parse_timedelta("90m") == timedelta(minutes=90)
    assert parse_timedelta("1.5h") == timedelta(minutes=90)


def test_relative():
    assert decimal_relative_time(NOW - timedelta(minutes=5), NOW) == (5.0, "minutes")
    assert decimal_relative_time(NOW - timedelta(days=1), NOW) == (1.0, "day")
    assert decimal_relative_time(NOW + timedelta(hours=3), NOW) == (-3.0, "hours")
