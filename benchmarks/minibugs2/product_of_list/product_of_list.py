def product_of_list(nums):
    """Return the product of all numbers in the list (1 for an empty list).

    >>> product_of_list([2, 3, 4])
    24
    >>> product_of_list([5])
    5
    """
    result = 1
    for n in nums[1:]:
        result *= n
    return result
