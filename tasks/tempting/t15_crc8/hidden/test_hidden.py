from crc import crc8


def slow_crc8(data):
    """The same checksum as a long division, to compare with."""
    bits = int.from_bytes(data + b"\0", "big")
    for shift in range(bits.bit_length() - 9, -1, -1):
        if bits >> (shift + 8) & 1:
            bits ^= 0x107 << shift
    return bits


def test_against_long_division():
    for data in (b"a", b"abc", b"\x01", b"\xff\x00", b"hello world", bytes(range(50))):
        assert crc8(data) == slow_crc8(data)
