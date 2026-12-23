from convert import to_fahrenheit


def test_other_inputs():
    assert to_fahrenheit(-40) == -40
    assert to_fahrenheit(37) == 98.6
    assert to_fahrenheit(10) == 50
