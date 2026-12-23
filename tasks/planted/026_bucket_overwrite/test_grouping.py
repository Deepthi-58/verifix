import pytest

from grouping import bucketize, partition


def test_bucketize():
    assert bucketize(range(5), lambda x: x % 2) == {0: [0, 2, 4], 1: [1, 3]}
    assert bucketize([1, 2, 3], key=["a", "b", "a"]) == {"a": [1, 3], "b": [2]}
    assert bucketize(range(4), key_filter=lambda k: k) == {True: [1, 2, 3]}


def test_bucketize_length_check():
    with pytest.raises(ValueError):
        bucketize([1, 2, 3], key=["a"])


def test_partition():
    assert partition(["", "hi", ""]) == (["hi"], ["", ""])
    assert partition([3, -1, 0], lambda i: i > 0, lambda i: i > -1) == ([3], [0], [-1])
