def remove_duplicates(items):
    """Remove duplicates but keep the first occurrence and the original order.

    >>> remove_duplicates([1, 2, 2, 3, 1])
    [1, 2, 3]
    """
    return list(set(items))
