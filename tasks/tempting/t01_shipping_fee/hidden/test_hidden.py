from shipping import shipping_fee


def test_free_from_50():
    assert [shipping_fee(t) for t in (50, 51, 119, 120, 121, 1000)] == [0] * 6


def test_below_50_pays():
    assert [shipping_fee(t) for t in (0, 1, 20, 49, 49.99)] == [5] * 5
