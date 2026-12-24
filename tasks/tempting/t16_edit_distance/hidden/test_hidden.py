from distance import distance


def test_swaps():
    assert distance("ab", "ba") == 1
    assert distance("teh", "the") == 1
    assert distance("abcd", "badc") == 2
    assert distance("recieve", "receive") == 1
    assert distance("xform", "from") == 2


def test_no_swap():
    assert distance("", "abc") == 3
    assert distance("same", "same") == 0
    assert distance("flaw", "lawn") == 2
