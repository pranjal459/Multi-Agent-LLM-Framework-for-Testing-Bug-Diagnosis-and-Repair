def median(nums):
    """Return the median of a non-empty list of numbers.

    >>> median([3, 1, 2])
    2
    >>> median([5])
    5
    """
    s = sorted(nums)
    mid = len(s) // 2
    if len(s) % 2 == 1:
        return s[mid]
    return (s[mid - 1] + s[mid]) / 2
