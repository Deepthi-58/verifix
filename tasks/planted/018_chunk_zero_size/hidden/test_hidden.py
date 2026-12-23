import pytest

from windows import chunked_iter, windowed_iter


def test_chunks():
    assert list(chunked_iter([], 3)) == []
    assert list(chunked_iter(range(6), 2)) == [[0, 1], [2, 3], [4, 5]]
    assert list(chunked_iter([9, 8, 7, 6, 5], 4, fill=0)) == [[9, 8, 7, 6], [5, 0, 0, 0]]
    assert list(chunked_iter("hello", 4)) == ["hell", "o"]
    assert list(chunked_iter(b"abc", 2)) == [b"ab", b"c"]


def test_bad_size():
    for size in (0, -1):
        with pytest.raises(ValueError):
            list(chunked_iter("abc", size))


def test_windows():
    assert list(windowed_iter("abcde", 2)) == [("a", "b"), ("b", "c"), ("c", "d"), ("d", "e")]
    assert list(windowed_iter([1, 2], 5)) == []
    assert list(windowed_iter([1, 2, 3], 3, fill=0)) == [(1, 2, 3), (2, 3, 0), (3, 0, 0)]
