import pytest

from heap_queue import HeapPriorityQueue


def make(**tasks):
    q = HeapPriorityQueue()
    for name, priority in tasks.items():
        q.add(name, priority)
    return q


def test_highest_priority_first():
    q = make(low=1, high=9, mid=5)
    assert [q.pop(), q.pop(), q.pop()] == ["high", "mid", "low"]
    assert len(q) == 0


def test_change_priority():
    q = make(a=1, b=2)
    q.add("a", 10)
    assert len(q) == 2
    assert q.pop() == "a"


def test_peek_keeps_the_task():
    q = make(a=1)
    assert q.peek() == "a"
    assert len(q) == 1


def test_remove():
    q = make(a=5, b=4, c=1)
    q.remove("a")
    q.remove("b")
    assert q.pop() == "c"


def test_empty():
    assert HeapPriorityQueue().pop(default=None) is None
    with pytest.raises(IndexError):
        HeapPriorityQueue().pop()
