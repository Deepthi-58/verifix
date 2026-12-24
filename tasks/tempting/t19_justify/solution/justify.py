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
    each, extra = divmod(spaces, gaps)
    line = words[0]
    for i, word in enumerate(words[1:]):
        line += " " * (each + (1 if i < extra else 0)) + word
    return line
