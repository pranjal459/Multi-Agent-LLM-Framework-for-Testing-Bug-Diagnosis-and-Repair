def collatz_steps(n):
    """Return how many steps the Collatz process needs to reach 1 from n.
    Even numbers are halved, odd numbers become 3n + 1.

    >>> collatz_steps(6)
    8
    >>> collatz_steps(1)
    0
    """
    steps = 0
    while n != 1:
        if n % 2 == 0:
            n //= 2
        else:
            n = 3 * n + 1
        steps += 1
    return steps
