from initials import initials


def test_lower_case_name():
    assert initials("ada lovelace") == "AL"


def test_three_names():
    assert initials("Grace Brewster Hopper") == "G.B.H."
