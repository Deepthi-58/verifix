from easter import easter


def test_easter():
    assert easter(2023) == (4, 9)
    assert easter(2025) == (4, 20)
