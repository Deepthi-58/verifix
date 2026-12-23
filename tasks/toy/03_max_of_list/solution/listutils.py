def largest(items):
    """Return the largest number in a non-empty list."""
    best = items[0]
    for x in items[1:]:
        if x > best:
            best = x
    return best
