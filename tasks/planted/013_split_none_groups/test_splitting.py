from splitting import lstrip_iter, rstrip_iter, split_iter


def test_split_groups_none():
    assert list(split_iter(["a", None, None, "b", None])) == [["a"], ["b"]]


def test_split_with_separator():
    assert list(split_iter([1, 0, 2, 0], sep=0)) == [[1], [2], []]


def test_split_maxsplit():
    assert list(split_iter([1, 0, 2, 0, 3], sep=0, maxsplit=1)) == [[1], [2, 0, 3]]


def test_strip():
    assert list(lstrip_iter([0, 0, 1, 0, 2], 0)) == [1, 0, 2]
    assert list(rstrip_iter([1, 0, 0, 2, 0], 0)) == [1, 0, 0, 2]
