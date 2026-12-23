from sortedseq import _merge_sorted_binary as merge_two
from sortedseq import isdistinct, nth, take_nth, topk, unique


def test_merge():
    assert list(merge_two([[], [1, 2]])) == [1, 2]
    assert list(merge_two([[5], [1, 2, 3]])) == [1, 2, 3, 5]
    assert list(merge_two([[1, 8, 9], [2], [3, 3], [0, 10]])) == [0, 1, 2, 3, 3, 8, 9, 10]


def test_unique():
    assert "".join(unique("hello world")) == "helo wrd"
    assert list(unique([1, -1, 2, -2, 3], key=abs)) == [1, 2, 3]
    assert list(unique(["aa", "b", "cc", "d"], key=len)) == ["aa", "b"]


def test_isdistinct():
    assert isdistinct("World") and not isdistinct("Hello")
    assert isdistinct(iter("abc")) and not isdistinct(iter("abca"))


def test_topk_and_nth():
    rows = [{"n": 3}, {"n": 9}, {"n": 5}]
    assert topk(2, rows, key="n") == ({"n": 9}, {"n": 5})
    assert topk(3, [4, 2, 8, 6]) == (8, 6, 4)
    assert "".join(take_nth(3, "abcdefgh")) == "adg"
    assert nth(4, iter(range(10, 20))) == 14
