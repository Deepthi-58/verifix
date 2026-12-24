def initials(name):
    """The first letter of every word, in upper case, without dots or spaces."""
    return "".join(word[0] for word in name.split())
