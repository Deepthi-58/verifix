from filesize import natural_list, naturalsize


def test_decimal():
    assert naturalsize(300) == "300 Bytes"
    assert naturalsize(1000) == "1.0 kB"
    assert naturalsize(10 ** 28) == "10.0 RB"
    assert naturalsize(999950000) == "1.0 GB"
    assert naturalsize(1234567, format="%.3f") == "1.235 MB"


def test_binary_and_gnu():
    assert naturalsize(1024 ** 2, binary=True) == "1.0 MiB"
    assert naturalsize(5000, binary=True) == "4.9 KiB"
    assert naturalsize(300, gnu=True) == "300B"
    assert naturalsize(5 * 1024 ** 3, gnu=True) == "5.0G"
    assert naturalsize(-2500000) == "-2.5 MB"


def test_natural_list():
    assert natural_list([]) == ""
    assert natural_list([1]) == "1"
    assert natural_list([1, 2, 3, 4]) == "1, 2, 3 and 4"
