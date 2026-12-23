from stats import average


def test_other_inputs():
    assert average([1, 2]) == 1.5
    assert average([10, 0, 5, 5]) == 5
    assert average([-3, 3]) == 0
