import pytest

from nested import PathAccessError, get_path

DATA = {"a": {"b": [10, 20, {"c": None}]}}


def test_tuple_path():
    assert get_path(DATA, ("a", "b", 1)) == 20


def test_dotted_path():
    assert get_path(DATA, "a.b.0") == 10


def test_default():
    assert get_path(DATA, ("a", "x"), default=0) == 0
    assert get_path(DATA, ("a", "x"), default=None) is None


def test_missing_raises():
    with pytest.raises(PathAccessError) as err:
        get_path(DATA, ("a", "x"))
    assert "'x'" in str(err.value)
