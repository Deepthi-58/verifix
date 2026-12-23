from dedupe import one, redundant, same, unique_iter


def test_unique():
    assert list(unique_iter([1, 2, 1, 3, 2])) == [1, 2, 3]
    assert list(unique_iter(["hi", "ok", "bye"], key=len)) == ["hi", "bye"]


def test_redundant():
    assert redundant([1, 2, 3, 2, 3, 3]) == [2, 3]
    assert redundant([1, 2, 2, 2], groups=True) == [[2, 2, 2]]


def test_one():
    assert one([0, 0, "a"]) == "a"
    assert one([1, 1], default="no") == "no"


def test_same():
    assert same(["a", "a"]) is True
    assert same([1, 1, 2]) is False
    assert same([1, 1], ref=2) is False
