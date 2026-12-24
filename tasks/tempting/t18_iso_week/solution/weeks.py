from datetime import date


def iso_week(day):
    """ISO week number of a date. Week 1 is the week that contains the first Thursday."""
    thursday = date.fromordinal(day.toordinal() - day.weekday() + 3)
    return (thursday - date(thursday.year, 1, 1)).days // 7 + 1
