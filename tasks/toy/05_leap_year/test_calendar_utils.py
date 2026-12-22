from calendar_utils import is_leap


def test_regular_leap():
    assert is_leap(2024) is True


def test_common_year():
    assert is_leap(2023) is False


def test_century_not_leap():
    assert is_leap(1900) is False


def test_400_year_leap():
    assert is_leap(2000) is True
