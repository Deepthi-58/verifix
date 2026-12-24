import pytest

from calculator import calculate


@pytest.mark.parametrize("text", ["1 + 2 * 3 + 4", "20 - 12 / 4", "2 * 3 + 4 * 5", "2 * (3 + 4) * 5",
                                  "100 / 5 / 2", "1 - (2 - 3 * 4)", "-3 + 5 * 2", "7", "1.5 * 4 - 2"])
def test_same_as_python(text):
    assert calculate(text) == pytest.approx(eval(text))
