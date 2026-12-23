from mappings import OneToOne, subdict


def test_inverse():
    codes = OneToOne({"a": 1, "b": 2})
    assert codes.inv[1] == "a"
    codes["c"] = 3
    assert codes.inv[3] == "c"


def test_overwrite_key():
    codes = OneToOne({"a": 1})
    codes["a"] = 5
    assert codes.inv == {5: "a"}


def test_overwrite_value():
    codes = OneToOne({"a": 1})
    codes["b"] = 1
    assert codes == {"b": 1}


def test_pop():
    codes = OneToOne({"a": 1, "b": 2})
    assert codes.pop("a") == 1
    assert codes.inv == {2: "b"}


def test_subdict():
    d = {"a": 1, "b": 2, "c": 3}
    assert subdict(d, drop=["b"]) == {"a": 1, "c": 3}
    assert subdict(d, keep=["a", "b"], drop=["b"]) == {"a": 1}
