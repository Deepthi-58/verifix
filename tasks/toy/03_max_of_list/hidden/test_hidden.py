from listutils import largest


def test_other_inputs():
    assert largest([7]) == 7
    assert largest([1, 2, 3, 4]) == 4
    assert largest([0, -1, 0.5]) == 0.5
