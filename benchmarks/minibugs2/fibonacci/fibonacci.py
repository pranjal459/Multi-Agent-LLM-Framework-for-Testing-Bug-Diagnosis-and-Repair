def fibonacci(n):
    """Return the n-th Fibonacci number, with fibonacci(0) = 0 and fibonacci(1) = 1.

    >>> fibonacci(5)
    5
    >>> fibonacci(10)
    55
    """
    a, b = 0, 1
    for _ in range(n - 1):
        a, b = b, a + b
    return a
