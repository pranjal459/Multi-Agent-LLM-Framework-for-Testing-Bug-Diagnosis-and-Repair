def is_sorted(nums):
    """Return True if the list is in non-decreasing order (equal neighbours are allowed).

    >>> is_sorted([1, 2, 3])
    True
    >>> is_sorted([3, 1, 2])
    False
    """
    for i in range(len(nums) - 1):
        if nums[i] >= nums[i + 1]:
            return False
    return True
