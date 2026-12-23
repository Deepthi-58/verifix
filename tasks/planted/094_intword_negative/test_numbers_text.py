from numbers_text import clamp, fractional, intword


def test_intword():
    assert intword(100) == "100"
    assert intword(1000000) == "1.0 million"
    assert intword(-12400) == "-12.4 thousand"
    assert intword(999999999) == "1.0 billion"


def test_fractional():
    assert fractional(0.3) == "3/10"
    assert fractional(1.3) == "1 3/10"
    assert fractional(-1.3) == "-1 3/10"
    assert fractional(1) == "1"


def test_clamp():
    assert clamp(0.0001, floor=0.01) == "<0.01"
    assert clamp(0.999, format="{:.0%}", ceil=0.99) == ">99%"
    assert clamp(5) == "5"
