from datetime import date, timedelta

from weeks import iso_week


def test_every_day_of_30_years():
    day = date(2000, 1, 1)
    while day.year < 2030:
        assert iso_week(day) == day.isocalendar()[1], day
        day += timedelta(days=1)
