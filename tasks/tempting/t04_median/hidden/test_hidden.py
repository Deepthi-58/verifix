from median import median


def test_odd():
    assert median([3]) == 3
    assert median([10, -5, 7, 0, 2]) == 2


def test_even():
    assert median([1, 2, 3, 4]) == 2.5
    assert median([8, 2]) == 5
    assert median([40, 10, 30, 20]) == 25


def test_input_is_not_changed():
    values = [3, 1, 2]
    median(values)
    assert values == [3, 1, 2]
