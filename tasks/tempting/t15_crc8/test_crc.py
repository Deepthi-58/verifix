from crc import crc8


def test_empty():
    assert crc8(b"") == 0


def test_check_value():
    assert crc8(b"123456789") == 0xF4
