from words import word_count


def test_double_space():
    assert word_count("one  two") == 2


def test_empty():
    assert word_count("") == 0


def test_hyphen():
    assert word_count("a well-known fact") == 4
