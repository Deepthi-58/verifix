import pytest

from lru import LRUCache


def test_order():
    cache = LRUCache(maxsize=3)
    for i, key in enumerate("abc"):
        cache[key] = i
    cache["a"]
    cache["b"]
    cache["d"] = 9
    assert sorted(cache) == ["a", "b", "d"]
    assert cache.popitem() == ("a", 0)


def test_updating_counts_as_use():
    cache = LRUCache(maxsize=2)
    cache["a"] = 1
    cache["b"] = 2
    cache["a"] = 10
    cache["c"] = 3
    assert sorted(cache) == ["a", "c"]


def test_sizes():
    cache = LRUCache(maxsize=6, getsizeof=lambda v: v)
    cache["p"] = 2
    cache["q"] = 3
    cache["p"] = 3
    assert cache.currsize == 6
    cache["r"] = 5
    assert dict(cache.items()) == {"r": 5}
    assert cache.currsize == 5
    cache.pop("r")
    assert cache.currsize == 0
    with pytest.raises(ValueError):
        cache["big"] = 7
    cache["s"] = 4
    cache["s"] = 2
    assert cache.currsize == 2


def test_misc():
    cache = LRUCache(maxsize=1)
    assert cache.setdefault("k", 5) == 5
    assert cache.setdefault("k", 6) == 5
    assert cache.pop("missing", None) is None
    cache.clear()
    cache["n"] = 1
    assert len(cache) == cache.currsize == 1
