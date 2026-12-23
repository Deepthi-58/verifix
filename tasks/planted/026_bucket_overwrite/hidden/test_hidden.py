import pytest

from grouping import bucketize, partition


def test_bucketize():
    assert bucketize("banana", key=lambda c: c) == {"b": ["b"], "a": ["a"] * 3, "n": ["n", "n"]}
    assert bucketize(range(5), value_transform=lambda x: x * x) == {False: [0], True: [1, 4, 9, 16]}
    assert bucketize(range(9), key=lambda x: x % 3, key_filter=lambda k: k != 1) == {0: [0, 3, 6], 2: [2, 5, 8]}
    assert bucketize([5, 6], key=["x", "x"], value_transform=str) == {"x": ["5", "6"]}


def test_bucketize_length_check():
    with pytest.raises(ValueError):
        bucketize([1], key=["a", "b"])
    with pytest.raises(ValueError):
        bucketize("xyz", key=["a", "b"])


def test_partition():
    assert partition(range(6), lambda i: i % 2 == 0) == ([0, 2, 4], [1, 3, 5])
    assert partition([10, 5, 1], lambda i: i > 7, lambda i: i > 3, lambda i: i > 0) == ([10], [5], [1], [])
