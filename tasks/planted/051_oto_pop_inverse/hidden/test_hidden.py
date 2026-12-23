import pytest

from mappings import OneToOne, subdict


def check(oto):
    assert {v: k for k, v in oto.items()} == dict(oto.inv)


def test_stays_in_sync():
    oto = OneToOne({1: "x", 2: "y", 3: "z"})
    oto[1] = "w"
    check(oto)
    oto[4] = "z"
    assert 3 not in oto
    check(oto)
    assert oto.pop(2) == "y"
    check(oto)
    del oto[4]
    check(oto)
    assert oto.pop(99, None) is None


def test_inverse_side():
    oto = OneToOne({"a": 1})
    oto.inv[2] = "b"
    assert oto["b"] == 2
    with pytest.raises(ValueError):
        OneToOne.unique({"a": 1, "b": 1})


def test_subdict():
    d = {"x": 1, "y": 2, "z": 3}
    assert subdict(d) == d
    assert subdict(d, keep=["x", "z", "nope"]) == {"x": 1, "z": 3}
    assert subdict(d, keep=["x", "y"], drop=["x"]) == {"y": 2}
