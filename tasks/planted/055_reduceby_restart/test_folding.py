from folding import accumulate, frequencies, groupby, reduceby


def add(a, b):
    return a + b


def test_accumulate():
    assert list(accumulate(add, [1, 2, 3])) == [1, 3, 6]
    assert list(accumulate(add, [1, 2], 10)) == [10, 11, 13]


def test_groupby():
    assert groupby(len, ["cat", "mouse", "dog"]) == {3: ["cat", "dog"], 5: ["mouse"]}
    assert groupby("k", [{"k": 1}, {"k": 2}]) == {1: [{"k": 1}], 2: [{"k": 2}]}


def test_reduceby():
    assert reduceby(lambda x: x % 2, add, [1, 2, 3, 4]) == {1: 4, 0: 6}
    assert reduceby(lambda x: x % 2, add, [1, 2, 3], 100) == {1: 104, 0: 102}


def test_frequencies():
    assert frequencies("aab") == {"a": 2, "b": 1}
