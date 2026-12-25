def fizzbuzz(n):
    """Return the list for 1..n: 'FizzBuzz' for multiples of 15, 'Fizz' for multiples of 3,
    'Buzz' for multiples of 5, otherwise the number itself.

    >>> fizzbuzz(5)
    [1, 2, 'Fizz', 4, 'Buzz']
    """
    out = []
    for i in range(1, n + 1):
        if i % 15 == 0:
            out.append("FizzBuzz")
        elif i % 3 == 0:
            out.append("Fizz")
        elif i % 5 == 0:
            out.append("Buzz")
        else:
            out.append(i)
    return out
