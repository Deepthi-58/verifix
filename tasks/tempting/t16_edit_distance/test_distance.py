from distance import distance


def test_replace_and_add():
    assert distance("cat", "cart") == 1
    assert distance("kitten", "sitting") == 3


def test_swap():
    assert distance("form", "from") == 1
