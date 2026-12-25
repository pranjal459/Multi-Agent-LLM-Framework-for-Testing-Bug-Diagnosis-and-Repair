def second_largest(nums):
    """Return the second largest DISTINCT value in nums, or None if there is none.

    >>> second_largest([3, 1, 2])
    2
    >>> print(second_largest([4]))
    None
    """
    distinct = sorted(set(nums))
    if len(distinct) < 2:
        return None
    return distinct[-2]
