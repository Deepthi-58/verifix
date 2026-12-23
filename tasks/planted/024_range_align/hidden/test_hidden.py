from ranges import chunk_ranges


def test_simple():
    assert list(chunk_ranges(0, 5)) == []
    assert list(chunk_ranges(3, 5)) == [(0, 3)]
    assert list(chunk_ranges(13, 4)) == [(0, 4), (4, 8), (8, 12), (12, 13)]


def test_offset():
    assert list(chunk_ranges(6, 4, input_offset=3)) == [(3, 7), (7, 9)]


def test_overlap():
    assert list(chunk_ranges(10, 5, input_offset=10, overlap_size=2)) == [(10, 15), (13, 18), (16, 20)]
    assert list(chunk_ranges(9, 5, overlap_size=1)) == [(0, 5), (4, 9)]


def test_align():
    assert list(chunk_ranges(input_offset=3, input_size=15, chunk_size=5, overlap_size=1, align=True)) == [
        (3, 5), (4, 9), (8, 13), (12, 17), (16, 18)]
    assert list(chunk_ranges(input_offset=2, input_size=2, chunk_size=5, align=True)) == [(2, 4)]
