from dedupe import dedupe


def test_order():
    assert dedupe([3, 1, 3, 2, 1]) == [3, 1, 2]
    assert dedupe("mississippi") == ["m", "i", "s", "p"]
    assert dedupe([]) == []
    assert dedupe([5, 5, 5]) == [5]
