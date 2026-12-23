from humantext import bytes2human, human_readable_list, ordinalize


def test_ordinalize():
    assert ordinalize(1) == "1st"
    assert ordinalize(22) == "22nd"
    assert ordinalize(12) == "12th"
    assert ordinalize("hi") == "hi"


def test_bytes2human():
    assert bytes2human(1024) == "1K"
    assert bytes2human(128991) == "126K"
    assert bytes2human(-2048) == "-2K"


def test_human_readable_list():
    assert human_readable_list(["a", "b"]) == "a and b"
    assert human_readable_list(["a", "b", "c"]) == "a, b, and c"
    assert human_readable_list(["a", "b", "c"], oxford=False) == "a, b and c"
