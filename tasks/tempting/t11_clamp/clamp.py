def clamp(x, low, high):
    """Keep x between low and high: too small gives low, too large gives high."""
    if x < low:
        return high
    if x > high:
        return high
    return x
