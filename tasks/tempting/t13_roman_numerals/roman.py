VALUES = {"I": 1, "V": 5, "X": 10, "L": 50, "C": 100, "D": 500, "M": 1000}


def from_roman(text):
    """Convert a Roman numeral such as "XIV" to a number."""
    total = 0
    for letter in text:
        total += VALUES[letter]
    return total
