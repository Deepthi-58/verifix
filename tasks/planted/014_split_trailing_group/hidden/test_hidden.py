from splitting import lstrip_iter, rstrip_iter, split_iter


def test_split_groups_none():
    assert list(split_iter([None, None, "x", "y", None, None, None, "z"])) == [["x", "y"], ["z"]]


def test_split_with_separator():
    assert list(split_iter("a-b--c", sep="-")) == [["a"], ["b"], [], ["c"]]
    assert list(split_iter([5, 1, 6, 2], sep=[1, 2])) == [[5], [6], []]


def test_split_maxsplit():
    assert list(split_iter([1, 0, 2, 0, 3, 0, 4], sep=0, maxsplit=2)) == [[1], [2], [3, 0, 4]]
    assert list(split_iter([1, 0, 2], sep=0, maxsplit=0)) == [[1, 0, 2]]


def test_strip():
    assert list(lstrip_iter("xxaxb", "x")) == ["a", "x", "b"]
    assert list(rstrip_iter("axxxbxcxx", "x")) == list("axxxbxc")
    assert list(rstrip_iter("xx", "x")) == []
