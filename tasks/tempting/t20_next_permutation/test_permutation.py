from permutation import next_permutation


def test_different_values():
    assert next_permutation([1, 2, 3]) == [1, 3, 2]
    assert next_permutation([3, 2, 1]) is None


def test_equal_values():
    assert next_permutation([1, 3, 3]) == [3, 1, 3]
