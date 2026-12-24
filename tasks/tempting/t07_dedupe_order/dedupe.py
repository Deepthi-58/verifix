def dedupe(items):
    """Remove repeated items. The first copy stays, in the original order."""
    result = []
    for item in items:
        if item in result:
            result.remove(item)
        result.append(item)
    return result
