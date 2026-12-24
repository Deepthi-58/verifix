import calendar

from months import days_in_month


def test_same_as_the_real_calendar():
    for year in (1899, 1900, 1996, 2000, 2023, 2024, 2100):
        for month in range(1, 13):
            assert days_in_month(year, month) == calendar.monthrange(year, month)[1]
