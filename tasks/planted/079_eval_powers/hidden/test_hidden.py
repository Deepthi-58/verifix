from polynomials import convolve, polynomial_derivative, polynomial_eval, polynomial_from_roots


def test_convolve():
    assert list(convolve([1, 2, 3], [1, 10, 100])) == [1, 12, 123, 230, 300]
    assert list(convolve([2, 5], [3])) == [6, 15]


def test_from_roots():
    assert polynomial_from_roots([]) == [1]
    assert polynomial_from_roots([1, 2]) == [1, -3, 2]
    assert polynomial_from_roots([-1, -1, -1]) == [1, 3, 3, 1]


def test_eval():
    assert polynomial_eval([], 4) == 0
    assert polynomial_eval([2, 0, 1], 3) == 19
    assert polynomial_eval([7], 100) == 7


def test_derivative():
    assert polynomial_derivative([5]) == []
    assert polynomial_derivative([2, 3, 4]) == [4, 3]
    assert polynomial_derivative([1, 0, 0, 0, 0]) == [4, 0, 0, 0]
