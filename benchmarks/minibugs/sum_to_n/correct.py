def sum_to_n(n):
    """Return 1 + 2 + ... + n (0 when n is 0).

    >>> sum_to_n(4)
    10
    >>> sum_to_n(1)
    1
    """
    total = 0
    for i in range(1, n + 1):
        total += i
    return total
