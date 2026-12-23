from text import count_vowels


def test_other_inputs():
    assert count_vowels('') == 0
    assert count_vowels('AEIOU') == 5
    assert count_vowels('Rhythm') == 0
    assert count_vowels('Programming Is Fun') == 5
