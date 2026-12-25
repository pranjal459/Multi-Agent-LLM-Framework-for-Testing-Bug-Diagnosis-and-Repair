def to_binary(n):
    """Return the binary representation of a non-negative integer as a string (no prefix).

    >>> to_binary(5)
    '101'
    >>> to_binary(8)
    '1000'
    """
    if n == 0:
        return "0"
    digits = []
    while n > 0:
        digits.append(str(n % 2))
        n //= 2
    return "".join(reversed(digits))
