from mathutils import sum_to


def test_other_inputs():
    assert sum_to(1) == 1
    assert sum_to(100) == 5050
    assert sum_to(7) == 28
