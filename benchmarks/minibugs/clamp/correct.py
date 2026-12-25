def clamp(x, low, high):
    """Limit x to the range [low, high].

    >>> clamp(5, 0, 10)
    5
    >>> clamp(-3, 0, 10)
    0
    """
    return min(max(x, low), high)
