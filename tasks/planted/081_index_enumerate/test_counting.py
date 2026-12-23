from counting import iter_index, multinomial, sieve, unique_justseen


def test_iter_index():
    assert list(iter_index("AABCADEAF", "A")) == [0, 1, 4, 7]
    assert list(iter_index("AABCADEAF", "A", 1, 7)) == [1, 4]
    assert list(iter_index(iter("ABA"), "A", 1)) == [2]


def test_sieve():
    assert list(sieve(30)) == [2, 3, 5, 7, 11, 13, 17, 19, 23, 29]


def test_multinomial():
    assert multinomial(5, 2, 2, 1, 1) == 83160


def test_unique_justseen():
    assert "".join(unique_justseen("AAAABBBCCDAABBB")) == "ABCDAB"
    assert "".join(unique_justseen("ABBCcAD", str.lower)) == "ABCAD"
