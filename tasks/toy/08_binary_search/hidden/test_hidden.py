from search import index_of


def test_other_inputs():
    items = list(range(0, 40, 4))
    assert [index_of(items, x) for x in items] == list(range(10))
    assert index_of(items, 5) == -1
    assert index_of([], 1) == -1
