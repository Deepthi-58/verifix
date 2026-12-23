import pytest

from comparing import countby, diff, partition_all, tail


def test_diff():
    assert list(diff([1, 2, 3], [1, 2, 10, 100])) == [(3, 10)]
    assert list(diff([1, 2], [1, 2, 9], default=None)) == [(None, 9)]
    assert list(diff(["a", "b"], ["A", "c"], key=str.lower)) == [("b", "c")]
    with pytest.raises(TypeError):
        list(diff([1, 2]))


def test_partition_all():
    assert list(partition_all(2, [1, 2, 3, 4, 5])) == [(1, 2), (3, 4), (5,)]
    assert list(partition_all(3, iter([1, 2, 3, 4]))) == [(1, 2, 3), (4,)]


def test_countby():
    assert countby(len, ["cat", "mouse", "dog"]) == {3: 2, 5: 1}


def test_tail():
    assert tail(2, [10, 20, 30]) == [20, 30]
    assert tail(2, iter([10, 20, 30])) == (20, 30)
