from median import median


def test_unsorted():
    assert median([9, 1, 5]) == 5


def test_even_count():
    assert median([1, 2, 3, 4]) == 3
