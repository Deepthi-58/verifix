from itertools import permutations

from permutation import next_permutation


def test_walks_through_every_arrangement():
    for start in ([1, 2, 2, 3], [1, 1, 1], [0, 0, 1, 1], [1, 2, 3, 4], [5]):
        expected = [list(p) for p in sorted(set(permutations(start)))]
        found, current = [], sorted(start)
        while current is not None and len(found) <= len(expected):
            found.append(current)
            current = next_permutation(current)
        assert found == expected
