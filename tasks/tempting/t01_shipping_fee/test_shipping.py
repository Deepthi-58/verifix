from shipping import shipping_fee


def test_small_order_pays():
    assert shipping_fee(20) == 5


def test_limit_is_free():
    assert shipping_fee(50) == 0


def test_large_order():
    assert shipping_fee(120) == 5
