from shorten import shorten


def test_never_longer_than_width():
    text = "the quick brown fox"
    for width in range(3, 25):
        assert len(shorten(text, width)) <= width


def test_results():
    assert shorten("hello big world", 8) == "hello..."
    assert shorten("abcdef", 6) == "abcdef"
    assert shorten("abcdefg", 6) == "abc..."
