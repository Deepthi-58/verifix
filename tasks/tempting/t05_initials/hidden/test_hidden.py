from initials import initials


def test_initials():
    assert initials("Grace Brewster Hopper") == "GBH"
    assert initials("alan mathison turing") == "AMT"
    assert initials("  plato ") == "P"
    assert initials("") == ""
