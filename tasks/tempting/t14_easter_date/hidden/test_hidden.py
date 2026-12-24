from easter import easter


def test_known_dates():
    known = {1961: (4, 2), 1999: (4, 4), 2000: (4, 23), 2008: (3, 23), 2011: (4, 24), 2016: (3, 27),
             2019: (4, 21), 2024: (3, 31), 2026: (4, 5), 2038: (4, 25)}
    for year, date in known.items():
        assert easter(year) == date, year
