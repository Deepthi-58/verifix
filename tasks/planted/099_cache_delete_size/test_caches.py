import pytest

from lru import LRUCache


def test_evicts_least_recently_used():
    cache = LRUCache(maxsize=2)
    cache["a"] = 1
    cache["b"] = 2
    assert cache["a"] == 1
    cache["c"] = 3
    assert sorted(cache) == ["a", "c"]


def test_sizes():
    cache = LRUCache(maxsize=10, getsizeof=len)
    cache["x"] = "12345"
    cache["y"] = "1234"
    assert cache.currsize == 9
    cache["x"] = "1"
    assert cache.currsize == 5
    del cache["y"]
    assert cache.currsize == 1


def test_get_and_pop():
    cache = LRUCache(maxsize=2)
    cache["a"] = 1
    assert cache.get("zzz", 0) == 0
    assert cache.pop("a") == 1
    assert len(cache) == 0
    with pytest.raises(KeyError):
        cache.pop("a")


def test_clear():
    cache = LRUCache(maxsize=2)
    cache["a"] = 1
    cache.clear()
    assert cache.currsize == 0
