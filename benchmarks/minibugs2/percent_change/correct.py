def percent_change(old, new):
    """Return the percentage change from old to new, or None when old is 0.

    >>> percent_change(100, 150)
    50.0
    >>> print(percent_change(0, 5))
    None
    """
    if old == 0:
        return None
    return (new - old) / old * 100
