from sortedseq import _merge_sorted_binary as merge_two
from sortedseq import isdistinct, nth, take_nth, topk, unique


def test_merge():
    assert list(merge_two([[1, 4, 6], [2, 3, 7]])) == [1, 2, 3, 4, 6, 7]
    assert list(merge_two([[1, 2], [3], [0, 9]])) == [0, 1, 2, 3, 9]


def test_unique():
    assert list(unique([1, 2, 1, 3])) == [1, 2, 3]
    assert list(unique(["cat", "mouse", "dog"], key=len)) == ["cat", "mouse"]


def test_isdistinct():
    assert isdistinct([1, 2, 3]) and not isdistinct([1, 2, 1])
    assert not isdistinct(iter([1, 1]))


def test_topk_and_nth():
    assert topk(2, [1, 100, 10, 1000]) == (1000, 100)
    assert topk(1, ["Bob", "Charlie"], key=len) == ("Charlie",)
    assert list(take_nth(2, [10, 20, 30, 40, 50])) == [10, 30, 50]
    assert nth(1, iter("ABC")) == "B"
