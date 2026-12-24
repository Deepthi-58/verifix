from discount import discounted


def test_percentages():
    assert discounted(200, 10) == 180
    assert discounted(200, 25) == 150
    assert discounted(40, 100) == 0
    assert discounted(60, 50) == 30
