from ranges import chunk_ranges


def test_simple():
    assert list(chunk_ranges(10, 5)) == [(0, 5), (5, 10)]
    assert list(chunk_ranges(7, 5)) == [(0, 5), (5, 7)]


def test_offset():
    assert list(chunk_ranges(input_offset=10, input_size=10, chunk_size=5)) == [(10, 15), (15, 20)]


def test_overlap():
    assert list(chunk_ranges(input_offset=10, input_size=10, chunk_size=5, overlap_size=1)) == [
        (10, 15), (14, 19), (18, 20)]


def test_align():
    assert list(chunk_ranges(input_offset=4, input_size=15, chunk_size=5, align=True)) == [
        (4, 5), (5, 10), (10, 15), (15, 19)]
