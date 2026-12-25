def running_total(nums):
    """Return the list of cumulative sums.

    >>> running_total([1, 2, 3, 4])
    [1, 3, 6, 10]
    """
    out = []
    total = 0
    for n in nums:
        total += n
        out.append(total)
    return out
