from months import days_in_month


def test_february():
    assert days_in_month(2024, 2) == 29
    assert days_in_month(1900, 2) == 28


def test_other_months():
    assert days_in_month(2023, 1) == 31
    assert days_in_month(2023, 6) == 31
