from itertools import combinations

import pytest

from recipes import all_equal, before_and_after, grouper, nth_combination, roundrobin


def test_all_equal():
    assert all_equal([])
    assert all_equal([1, 2, 3], key=lambda x: x < 10)
    assert not all_equal([1, 1, 2, 1])


def test_roundrobin():
    assert list(roundrobin([1], [2, 3, 4], [], [5, 6])) == [1, 2, 5, 3, 6, 4]
    assert list(roundrobin()) == []
    assert list(roundrobin([1, 2, 3], [4])) == [1, 4, 2, 3]


def test_nth_combination():
    combos = list(combinations("abcdef", 3))
    assert [nth_combination("abcdef", 3, i) for i in range(len(combos))] == combos
    assert nth_combination("abcdef", 3, -2) == combos[-2]
    with pytest.raises(IndexError):
        nth_combination("abc", 2, 3)


def test_before_and_after():
    first, rest = before_and_after(lambda n: n < 3, iter([1, 2, 5, 1, 0]))
    assert (list(first), list(rest)) == ([1, 2], [5, 1, 0])


def test_grouper():
    assert list(grouper([1, 2, 3, 4], 2)) == [(1, 2), (3, 4)]
    assert list(grouper([1, 2, 3], 2)) == [(1, 2), (3, None)]
    assert list(grouper([1, 2, 3], 2, incomplete="ignore")) == [(1, 2)]
    with pytest.raises(ValueError):
        grouper([1], 2, incomplete="other")
