from clamp import clamp


def test_limits():
    assert clamp(15, 0, 10) == 10
    assert clamp(99, 1, 7) == 7
    assert clamp(-99, 1, 7) == 1
    assert [clamp(x, 2, 4) for x in range(7)] == [2, 2, 2, 3, 4, 4, 4]
