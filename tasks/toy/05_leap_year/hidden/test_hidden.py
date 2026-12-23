from calendar_utils import is_leap


def test_other_inputs():
    assert [y for y in range(1996, 2010) if is_leap(y)] == [1996, 2000, 2004, 2008]
    assert not is_leap(2100)
    assert is_leap(2400)
