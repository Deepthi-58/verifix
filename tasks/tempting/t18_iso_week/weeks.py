from datetime import date


def iso_week(day):
    """ISO week number of a date. Week 1 is the week that contains the first Thursday."""
    first = date(day.year, 1, 1)
    days = (day - first).days + first.weekday()
    return days // 7 + 1
