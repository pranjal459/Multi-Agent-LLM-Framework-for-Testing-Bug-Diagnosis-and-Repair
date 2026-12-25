def remove_duplicates(items):
    """Remove duplicates but keep the first occurrence and the original order.

    >>> remove_duplicates([1, 2, 2, 3, 1])
    [1, 2, 3]
    """
    seen = set()
    out = []
    for x in items:
        if x not in seen:
            seen.add(x)
            out.append(x)
    return out
