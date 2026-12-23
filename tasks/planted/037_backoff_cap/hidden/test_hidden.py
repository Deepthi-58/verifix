import pytest

from backoff import backoff_iter, ceil, clamp, floor


def test_backoff():
    assert list(backoff_iter(0.25, 100.0, factor=10)) == [0.25, 2.5, 25.0, 100.0]
    assert list(backoff_iter(3, 5, count=4)) == [3.0, 5.0, 5.0, 5.0]
    assert list(backoff_iter(1, 16)) == [1.0, 2.0, 4.0, 8.0, 16.0]


def test_clamp():
    assert clamp(3, 0, 5) == 3
    assert clamp(123, upper=7) == 7
    assert clamp(-8.5, lower=-2) == -2


def test_ceil_and_floor():
    assert ceil(7, options=[9, 3, 7]) == 7
    assert ceil(1.2) == 2
    assert floor(8, options=[9, 3, 7]) == 7
    assert floor(3, options=[9, 3, 7]) == 3
    with pytest.raises(ValueError):
        ceil(10, options=[9, 3, 7])
    with pytest.raises(ValueError):
        floor(1, options=[9, 3, 7])
