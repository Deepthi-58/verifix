import pytest

from windows import chunked_iter, windowed_iter


def test_chunks():
    assert list(chunked_iter(range(7), 3)) == [[0, 1, 2], [3, 4, 5], [6]]
    assert list(chunked_iter(range(4), 3, fill=None)) == [[0, 1, 2], [3, None, None]]
    assert list(chunked_iter("abcde", 2)) == ["ab", "cd", "e"]


def test_bad_size():
    with pytest.raises(ValueError):
        list(chunked_iter([1, 2], 0))


def test_windows():
    assert list(windowed_iter(range(4), 3)) == [(0, 1, 2), (1, 2, 3)]
    assert list(windowed_iter(range(3), 2, fill="-")) == [(0, 1), (1, 2), (2, "-")]
