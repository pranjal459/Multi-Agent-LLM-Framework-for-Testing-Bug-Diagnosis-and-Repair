def flatten(nested):
    """Flatten arbitrarily nested lists into one flat list.

    >>> flatten([1, [2, 3], [[4]], 5])
    [1, 2, 3, 4, 5]
    """
    result = []
    for item in nested:
        if isinstance(item, list):
            result.append(flatten(item))
        else:
            result.append(item)
    return result
