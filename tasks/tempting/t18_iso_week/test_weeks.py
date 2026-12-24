from datetime import date

from weeks import iso_week


def test_middle_of_the_year():
    assert iso_week(date(2024, 6, 12)) == 24


def test_new_year():
    assert iso_week(date(2021, 1, 1)) == 53
    assert iso_week(date(2024, 12, 30)) == 1
