import pytest

from backoff import backoff_iter, ceil, clamp, floor

SIZES = [1.5, 2.5, 4, 6, 10]


def test_backoff():
    assert list(backoff_iter(1, 10, count=6)) == [1.0, 2.0, 4.0, 8.0, 10.0, 10.0]
    assert list(backoff_iter(1, 8)) == [1.0, 2.0, 4.0, 8.0]


def test_clamp():
    assert clamp(-1, 0, 5) == 0
    assert clamp(9, 0, 5) == 5
    with pytest.raises(ValueError):
        clamp(1, 5, 0)


def test_ceil_and_floor():
    assert ceil(3.5, options=SIZES) == 4
    assert ceil(4, options=SIZES) == 4
    assert floor(3.5, options=SIZES) == 2.5
    assert floor(2.5, options=SIZES) == 2.5
