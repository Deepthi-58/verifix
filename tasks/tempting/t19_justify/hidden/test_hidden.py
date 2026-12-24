from justify import justify


def test_even():
    assert justify(["a", "b", "c"], 9) == "a   b   c"


def test_uneven():
    assert justify(["a", "b", "c", "d"], 12) == "a   b   c  d"
    assert justify(["what", "must", "be"], 14) == "what  must  be"
    assert justify(["example", "of", "text"], 16) == "example  of text"


def test_tight():
    assert justify(["a", "b"], 3) == "a b"
