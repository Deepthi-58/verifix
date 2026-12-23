import pytest

from dicts import dissoc, get_in, merge_with, update_in


def test_merge_with():
    assert merge_with(sum, {"a": 1, "b": 2}, {"a": 10}) == {"a": 11, "b": 2}
    assert merge_with(max, [{"a": 1}, {"a": 5}]) == {"a": 5}


def test_dissoc():
    d = {"x": 1, "y": 2, "z": 3}
    assert dissoc(d, "y") == {"x": 1, "z": 3}
    assert dissoc(d, "x", "y") == {"z": 3}
    assert d == {"x": 1, "y": 2, "z": 3}


def test_update_in():
    assert update_in({"a": {"b": 1}}, ["a", "b"], lambda x: x + 1) == {"a": {"b": 2}}
    assert update_in({}, ["a", "b"], str, default=5) == {"a": {"b": "5"}}


def test_get_in():
    d = {"a": {"b": [1, 2]}}
    assert get_in(["a", "b", 1], d) == 2
    assert get_in(["a", "x"], d, default=0) == 0
    with pytest.raises(KeyError):
        get_in(["a", "x"], d, no_default=True)
