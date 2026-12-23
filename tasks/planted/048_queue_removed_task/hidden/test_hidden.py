import pytest

from heap_queue import HeapPriorityQueue


def test_order_and_ties():
    q = HeapPriorityQueue()
    for name, priority in [("first", 3), ("second", 3), ("urgent", 7), ("none", None)]:
        q.add(name, priority)
    assert [q.pop() for _ in range(4)] == ["urgent", "first", "second", "none"]
    assert len(q) == 0


def test_change_priority_many_times():
    q = HeapPriorityQueue()
    q.add("x", 1)
    q.add("y", 2)
    q.add("x", 3)
    q.add("x", 0)
    q.add("y", -1)
    assert len(q) == 2
    assert [q.pop(), q.pop()] == ["x", "y"]
    assert q.pop(default="empty") == "empty"


def test_remove_and_peek():
    q = HeapPriorityQueue()
    q.add("a", 9)
    q.add("b", 8)
    q.add("c", 7)
    q.remove("a")
    q.remove("b")
    assert q.peek() == "c"
    assert q.pop() == "c"
    with pytest.raises(KeyError):
        q.remove("c")


def test_empty():
    q = HeapPriorityQueue()
    assert q.peek(default=None) is None
    with pytest.raises(IndexError):
        q.peek()
