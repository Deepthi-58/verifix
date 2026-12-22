from mathutils import sum_to


def test_sum_to_small():
    assert sum_to(3) == 6


def test_sum_to_ten():
    assert sum_to(10) == 55


def test_sum_to_zero():
    assert sum_to(0) == 0
