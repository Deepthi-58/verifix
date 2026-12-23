from dedupe import one, redundant, same, unique_iter


def test_unique():
    assert "".join(unique_iter("mississippi")) == "misp"
    assert list(unique_iter(["A", "b", "a", "B"], key=str.lower)) == ["A", "b"]


def test_redundant():
    assert redundant([1, 2, 3, 4]) == []
    assert redundant(["hi", "Hi", "HI", "hello"], key=str.lower) == ["Hi"]
    assert redundant(list("abcabca"), groups=True) == [["a", "a", "a"], ["b", "b"], ["c", "c"]]


def test_one():
    assert one([10, 20, 30, 42], key=lambda i: i > 40) == 42
    assert one([0, None], default=5) == 5
    assert one([3, 4, 0]) is None


def test_same():
    assert same([]) is True
    assert same([[], []], ref="test") is False
    assert same([3, 3, 3], ref=3) is True
    assert same([1, 2]) is False
