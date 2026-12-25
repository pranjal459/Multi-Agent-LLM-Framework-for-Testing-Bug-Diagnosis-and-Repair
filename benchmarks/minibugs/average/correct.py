def average(nums):
    """Return the mean of a list of numbers; an empty list has mean 0.

    >>> average([2, 4, 6])
    4.0
    >>> average([10])
    10.0
    """
    if not nums:
        return 0
    return sum(nums) / len(nums)
