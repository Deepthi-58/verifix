from polynomials import convolve, polynomial_derivative, polynomial_eval, polynomial_from_roots


def test_convolve():
    assert list(convolve([1, -1, -20], [1, -3])) == [1, -4, -17, 60]


def test_from_roots():
    assert polynomial_from_roots([5, -4, 3]) == [1, -4, -17, 60]


def test_eval():
    assert polynomial_eval([1, -4, -17, 60], 2) == 18


def test_derivative():
    assert polynomial_derivative([1, -4, -17, 60]) == [3, -8, -17]
