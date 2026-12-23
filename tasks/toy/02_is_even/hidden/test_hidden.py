from numbers_util import is_even


def test_other_inputs():
    assert [is_even(n) for n in range(6)] == [True, False] * 3
    assert is_even(-2) is True
    assert is_even(-3) is False
