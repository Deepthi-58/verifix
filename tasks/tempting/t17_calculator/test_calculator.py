from calculator import calculate


def test_left_to_right():
    assert calculate("10 - 4 - 3") == 3


def test_order():
    assert calculate("2 + 3 * 4") == 14


def test_brackets():
    assert calculate("(2 + 3) * 4") == 20
