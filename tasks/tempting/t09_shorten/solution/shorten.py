def shorten(text, width):
    """Cut text to at most `width` characters. Cut text ends with "...", which counts too."""
    if len(text) <= width:
        return text
    return text[:width - 3] + "..."
