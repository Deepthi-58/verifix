from grades import letter_grade


def test_top():
    assert letter_grade(90) == "A"


def test_middle():
    assert letter_grade(75) == "C"
    assert letter_grade(85) == "A"


def test_fail():
    assert letter_grade(12) == "F"
