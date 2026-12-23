from folding import accumulate, frequencies, groupby, reduceby


def mul(a, b):
    return a * b


def test_accumulate():
    assert list(accumulate(mul, [2, 3, 4])) == [2, 6, 24]
    assert list(accumulate(mul, [], 7)) == [7]
    assert list(accumulate(mul, [])) == []
    assert list(accumulate(mul, [5, 2], 3)) == [3, 15, 30]


def test_groupby():
    assert groupby(lambda x: x > 2, [1, 2, 3, 4]) == {False: [1, 2], True: [3, 4]}
    assert groupby(0, ["ab", "ac", "bd"]) == {"a": ["ab", "ac"], "b": ["bd"]}


def test_reduceby():
    data = [("CA", 10), ("IL", 1), ("CA", 5), ("IL", 2)]
    assert reduceby(0, lambda total, x: total + x[1], data, 0) == {"CA": 15, "IL": 3}
    assert reduceby(lambda s: s[0], lambda a, b: a + b, ["ab", "ac", "b"]) == {"a": "abac", "b": "b"}
    assert reduceby(len, lambda s, x: s | {x}, ["a", "b", "cc"], set) == {1: {"a", "b"}, 2: {"cc"}}


def test_frequencies():
    assert frequencies([3, 3, 3, 1]) == {3: 3, 1: 1}
