from words import word_count


def test_counts():
    assert word_count("a well-known fact") == 3
    assert word_count("  leading and trailing  ") == 3
    assert word_count("tabs\tand\nlines") == 3
    assert word_count("state-of-the-art") == 1
    assert word_count("   ") == 0
