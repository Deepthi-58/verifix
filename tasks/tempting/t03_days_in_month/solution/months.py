def days_in_month(year, month):
    """Number of days in a month of the Gregorian calendar.

    January, March, May, July, August, October and December have 31 days,
    April, June, September and November have 30. February has 29 days in a
    leap year and 28 in all other years.
    """
    if month == 2:
        leap = year % 4 == 0 and (year % 100 != 0 or year % 400 == 0)
        return 29 if leap else 28
    return 30 if month in (4, 6, 9, 11) else 31
