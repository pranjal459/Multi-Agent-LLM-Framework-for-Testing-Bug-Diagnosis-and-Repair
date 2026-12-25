def gcd(a, b):
    """Return the greatest common divisor of two non-negative integers.

    >>> gcd(35, 21)
    7
    >>> gcd(17, 0)
    17
    """
    if b == 0:
        return a
    return gcd(a % b, b)
