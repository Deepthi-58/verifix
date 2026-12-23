from sequences import interleave, interpose, partition, sliding_window


def test_interleave():
    assert "".join(interleave(("ABCD", "XY"))) == "AXBYCD"


def test_interpose():
    assert list(interpose("-", [1, 2, 3])) == [1, "-", 2, "-", 3]


def test_partition():
    assert list(partition(2, [1, 2, 3, 4, 5])) == [(1, 2), (3, 4)]
    assert list(partition(2, [1, 2, 3], pad=0)) == [(1, 2), (3, 0)]


def test_sliding_window():
    assert list(sliding_window(2, [1, 2, 3, 4])) == [(1, 2), (2, 3), (3, 4)]
