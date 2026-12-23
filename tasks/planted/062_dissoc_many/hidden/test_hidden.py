import pytest

from dicts import dissoc, get_in, merge_with, update_in


def test_merge_with():
    assert merge_with(list, {1: "a"}, {1: "b", 2: "c"}, {1: "d"}) == {1: ["a", "b", "d"], 2: ["c"]}
    assert merge_with(sum, [{"k": 2}, {"k": 3}, {"j": 1}]) == {"k": 5, "j": 1}


def test_dissoc():
    d = {i: str(i) for i in range(10)}
    assert dissoc(d, 3, 4) == {i: str(i) for i in range(10) if i not in (3, 4)}
    assert dissoc(d, *range(9)) == {9: "9"}
    assert dissoc(d, "missing") == d
    assert len(d) == 10


def test_update_in():
    d = {"p": {"q": {"r": 5}, "other": 1}, "s": 0}
    assert update_in(d, ["p", "q", "r"], lambda x: x * 2) == {"p": {"q": {"r": 10}, "other": 1}, "s": 0}
    assert d["p"]["q"]["r"] == 5
    assert update_in({1: "foo"}, [2, 3, 4], lambda x: x + 1, 0) == {1: "foo", 2: {3: {4: 1}}}


def test_get_in():
    d = {"items": [{"id": 7}]}
    assert get_in(["items", 0, "id"], d) == 7
    assert get_in(["items", 3, "id"], d) is None
    assert get_in(["items", "id"], d, "?") == "?"
    with pytest.raises(IndexError):
        get_in(["items", 9], d, no_default=True)
