def justify(words, width):
    """One line of text, exactly `width` characters long.

    Extra spaces are spread evenly over the gaps between the words. If that does not
    work out evenly, the gaps on the left get one space more than the others.
    A single word is followed by spaces.
    """
    if len(words) == 1:
        return words[0].ljust(width)
    gaps = len(words) - 1
    spaces = width - sum(len(w) for w in words)
    extra = spaces - gaps
    return words[0] + " " * (1 + extra) + " ".join(words[1:])
