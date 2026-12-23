import pytest

from nested import PathAccessError, get_path

ROOT = {"users": [{"name": "Ana", "tags": ["x", "y"]}, {"name": "Bo", "tags": []}], "n": 3}


def test_tuple_path():
    assert get_path(ROOT, ("users", 0, "tags", 1)) == "y"
    assert get_path(ROOT, ()) == ROOT


def test_dotted_path():
    assert get_path(ROOT, "users.1.name") == "Bo"


def test_default():
    assert get_path(ROOT, "users.1.tags.0", default="none") == "none"
    assert get_path(ROOT, ("n", "deeper"), default=-1) == -1
    assert get_path(ROOT, ("zzz",), default=None) is None


def test_missing_raises():
    with pytest.raises(PathAccessError) as err:
        get_path(ROOT, ("users", 7, "name"))
    assert err.value.seg == 7
    assert "could not access 7" in str(err.value)
    with pytest.raises(KeyError):
        get_path(ROOT, "nothing")
