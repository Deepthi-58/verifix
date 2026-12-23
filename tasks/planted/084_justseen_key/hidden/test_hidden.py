from counting import iter_index, multinomial, sieve, unique_justseen


def test_iter_index():
    assert list(iter_index([3, 1, 3, 3], 3)) == [0, 2, 3]
    assert list(iter_index([3, 1, 3, 3], 3, 1, 3)) == [2]
    assert list(iter_index(iter([7, 7, 0, 7]), 7, 1)) == [1, 3]
    assert list(iter_index("abc", "z")) == []


def test_sieve():
    assert list(sieve(2)) == []
    assert list(sieve(3)) == [2]
    primes = [n for n in range(2, 400) if all(n % d for d in range(2, n))]
    assert list(sieve(400)) == primes


def test_multinomial():
    assert multinomial(3, 4, 2) == 1260
    assert multinomial(1, 1, 1, 1) == 24
    assert multinomial(5, 7) == 792


def test_unique_justseen():
    assert list(unique_justseen([1, 1, 2, 2, 1])) == [1, 2, 1]
    assert list(unique_justseen([1, -1, 2, -2, 3], abs)) == [1, 2, 3]
