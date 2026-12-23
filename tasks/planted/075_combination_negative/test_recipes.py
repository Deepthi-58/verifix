import pytest

from recipes import all_equal, before_and_after, grouper, nth_combination, roundrobin


def test_all_equal():
    assert all_equal("aaaa")
    assert not all_equal("aaab")
    assert all_equal("AaaA", key=str.casefold)


def test_roundrobin():
    assert "".join(roundrobin("ABC", "D", "EF")) == "ADEBFC"
    assert "".join(roundrobin("ABCD", "E")) == "AEBCD"


def test_nth_combination():
    assert nth_combination(range(5), 3, 5) == (0, 3, 4)
    assert nth_combination(range(4), 2, -1) == (2, 3)


def test_before_and_after():
    first, rest = before_and_after(str.isupper, iter("ABCdEf"))
    assert ("".join(first), "".join(rest)) == ("ABC", "dEf")


def test_grouper():
    assert list(grouper("ABCDE", 3, fillvalue="x")) == [("A", "B", "C"), ("D", "E", "x")]
    assert list(grouper("ABCDE", 3, incomplete="ignore")) == [("A", "B", "C")]
    with pytest.raises(ValueError):
        list(grouper("ABCDE", 3, incomplete="strict"))
