from factorial import factorial


def test_other_inputs():
    assert [factorial(n) for n in range(5)] == [1, 1, 2, 6, 24]
    assert factorial(10) == 3628800
