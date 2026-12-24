from grades import letter_grade


def test_every_limit():
    scores = [100, 91, 90, 89, 85, 80, 79, 70, 69, 0]
    assert "".join(letter_grade(s) for s in scores) == "AAABBBCCFF"
