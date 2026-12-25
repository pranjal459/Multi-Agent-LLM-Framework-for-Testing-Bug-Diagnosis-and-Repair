def rotate_left(items, k):
    """Rotate the list left by k positions (k may be larger than the list); returns a new list.

    >>> rotate_left([1, 2, 3, 4, 5], 2)
    [3, 4, 5, 1, 2]
    """
    if not items:
        return []
    k %= len(items)
    return items[k:] + items[:k]
