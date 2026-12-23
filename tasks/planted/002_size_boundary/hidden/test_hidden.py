from humantext import bytes2human, human_readable_list, ordinalize


def test_ordinalize():
    assert [ordinalize(n) for n in (3, 11, 13, 21, 111, 112, 1003)] == [
        "3rd", "11th", "13th", "21st", "111th", "112th", "1003rd"]
    assert ordinalize(2, ext_only=True) == "nd"


def test_bytes2human():
    assert bytes2human(1023) == "1023B"
    assert bytes2human(1024 ** 2) == "1M"
    assert bytes2human(1024 ** 8) == "1Y"
    assert bytes2human(-3 * 1024 ** 3) == "-3G"
    assert bytes2human(0, 2) == "0.00B"


def test_human_readable_list():
    assert human_readable_list([]) == ""
    assert human_readable_list(["x"]) == "x"
    assert human_readable_list(["x", "y"], conjunction="or") == "x or y"
    assert human_readable_list(["w", "x", "y", "z"], conjunction="or") == "w, x, y, or z"
    assert human_readable_list(["w", "x", "y"], ";", "or", oxford=False) == "w; x or y"
