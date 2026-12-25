def max_of_list(nums):
    """Return the largest number in a non-empty list.

    >>> max_of_list([3, 9, 2])
    9
    >>> max_of_list([1])
    1
    """
    best = nums[0]
    for n in nums:
        if n > best:
            best = n
    return best
