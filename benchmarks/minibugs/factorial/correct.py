def factorial(n):
    """Return n! (factorial of a non-negative integer); 0! is 1.

    >>> factorial(5)
    120
    >>> factorial(1)
    1
    """
    result = 1
    for i in range(2, n + 1):
        result *= i
    return result
