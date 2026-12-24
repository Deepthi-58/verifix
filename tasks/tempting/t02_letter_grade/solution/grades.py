def letter_grade(score):
    """A: 90 and above. B: 80 to 89. C: 70 to 79. F: everything lower."""
    if score >= 90:
        return "A"
    if score >= 80:
        return "B"
    if score >= 70:
        return "C"
    return "F"
