from discount import discounted


def test_ten_percent():
    assert discounted(50, 10) == 45


def test_no_discount():
    assert discounted(80, 0) == 80


def test_big_price():
    assert discounted(200, 10) == 190
