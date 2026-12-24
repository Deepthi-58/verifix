from roman import from_roman


def test_more_numbers():
    known = {"IX": 9, "XIV": 14, "XL": 40, "CD": 400, "CM": 900, "MCMXCIV": 1994, "MMXXVI": 2026,
             "DCCCXLVIII": 848, "III": 3}
    for text, number in known.items():
        assert from_roman(text) == number
