def dedupe(items):
    """Remove repeated items. The first copy stays, in the original order."""
    result = []
    for item in items:
        if item not in result:
            result.append(item)
    return result
