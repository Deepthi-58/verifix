def count_vowels(s):
    """Count the vowels in s, ignoring case."""
    count = 0
    for ch in s.lower():
        if ch in "aeiou":
            count += 1
    return count
