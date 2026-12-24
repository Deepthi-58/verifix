from dedupe import dedupe


def test_first_copy_stays():
    assert dedupe(["b", "a", "b"]) == ["b", "a"]


def test_numbers():
    assert dedupe([3, 1, 3, 2, 1]) == [1, 2, 3]
