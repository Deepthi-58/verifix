import pytest

from comparing import countby, diff, partition_all, tail


def test_diff():
    assert list(diff("abc", "abd", "abc")) == [("c", "d", "c")]
    assert list(diff([[1, 5], [1, 6]])) == [(5, 6)]
    assert list(diff([1], [1, 2, 3], default=0)) == [(0, 2), (0, 3)]
    assert list(diff([1, -2], [-1, 3], key=abs)) == [(-2, 3)]
    with pytest.raises(TypeError):
        list(diff())


def test_partition_all():
    assert list(partition_all(4, "abcdefghi")) == [tuple("abcd"), tuple("efgh"), ("i",)]
    assert list(partition_all(4, iter("abcdef"))) == [tuple("abcd"), ("e", "f")]
    assert list(partition_all(2, [])) == []
    assert list(partition_all(2, [1, 2])) == [(1, 2)]


def test_countby():
    assert countby("k", [{"k": 1}, {"k": 1}, {"k": 0}]) == {1: 2, 0: 1}


def test_tail():
    assert tail(3, "abcdef") == "def"
    assert tail(5, (n for n in range(3))) == (0, 1, 2)
    assert tail(2, iter("abcd")) == ("c", "d")
