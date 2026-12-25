def last_element(items):
    """Return the last element of a list, or None if the list is empty.

    >>> last_element([1, 2, 3])
    3
    >>> print(last_element([]))
    None
    """
    if not items:
        return None
    return items[len(items) - 1]
