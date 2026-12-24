def parse_flag(text):
    """True for yes, true, on and 1, in upper or lower case. False for every other text."""
    return text.strip().lower() in ("yes", "true", "on", "1")
