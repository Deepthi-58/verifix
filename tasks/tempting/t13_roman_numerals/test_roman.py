from roman import from_roman


def test_simple():
    assert from_roman("XVI") == 16


def test_smaller_before_larger():
    assert from_roman("IV") == 4
    assert from_roman("XC") == 90
