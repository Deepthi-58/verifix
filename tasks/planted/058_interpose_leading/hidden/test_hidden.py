from sequences import interleave, interpose, partition, sliding_window


def test_interleave():
    assert list(interleave([[1, 2, 3], [4], [5, 6]])) == [1, 4, 5, 2, 6, 3]
    assert list(interleave([[], [1, 2]])) == [1, 2]


def test_interpose():
    assert list(interpose("a", [])) == []
    assert list(interpose(0, ["x"])) == ["x"]
    assert "".join(interpose(", ", ["p", "q", "r"])) == "p, q, r"


def test_partition():
    assert list(partition(3, "abcdefg")) == [("a", "b", "c"), ("d", "e", "f")]
    assert list(partition(3, "abcd", pad=None)) == [("a", "b", "c"), ("d", None, None)]


def test_sliding_window():
    assert list(sliding_window(3, "abcde")) == [("a", "b", "c"), ("b", "c", "d"), ("c", "d", "e")]
    assert list(sliding_window(4, [1, 2])) == []
