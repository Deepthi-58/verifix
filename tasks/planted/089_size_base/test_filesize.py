from filesize import natural_list, naturalsize


def test_decimal():
    assert naturalsize(3000000) == "3.0 MB"
    assert naturalsize(1) == "1 Byte"
    assert naturalsize(999999) == "1.0 MB"


def test_binary_and_gnu():
    assert naturalsize(3000, binary=True) == "2.9 KiB"
    assert naturalsize(3000, gnu=True) == "2.9K"
    assert naturalsize(-4096, binary=True) == "-4.0 KiB"


def test_natural_list():
    assert natural_list(["one", "two", "three"]) == "one, two and three"
    assert natural_list(["one", "two"]) == "one and two"
