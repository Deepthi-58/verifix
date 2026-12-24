from shorten import shorten


def test_short_text_is_unchanged():
    assert shorten("hello", 10) == "hello"


def test_cut():
    assert shorten("abcdefghij", 6) == "abc..."


def test_sentence():
    assert shorten("hello big world", 8) == "hello bi..."
