from numbers_text import clamp, fractional, intword


def test_intword():
    assert intword(999) == "999"
    assert intword(1000) == "1.0 thousand"
    assert intword("1234000", "%0.3f") == "1.234 million"
    assert intword(-1000000) == "-1.0 million"
    assert intword(999960) == "1.0 million"
    assert intword("abc") == "abc"


def test_fractional():
    assert fractional(1 / 3) == "1/3"
    assert fractional(-0.5) == "-1/2"
    assert fractional(-2.25) == "-2 1/4"
    assert fractional(2.9999999) == "3"
    assert fractional("ten") == "ten"


def test_clamp():
    assert clamp(None) is None
    assert clamp(0.99, format="{:.0%}", ceil=0.99) == "99%"
    assert clamp(2, floor=3, floor_token="under ") == "under 3"
    assert clamp(12, ceil=10) == ">10"
