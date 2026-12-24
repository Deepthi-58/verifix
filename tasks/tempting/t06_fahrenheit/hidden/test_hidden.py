from temperature import to_fahrenheit


def test_known_points():
    assert to_fahrenheit(100) == 212
    assert to_fahrenheit(-40) == -40
    assert to_fahrenheit(20) == 68
    assert to_fahrenheit(35) == 95
