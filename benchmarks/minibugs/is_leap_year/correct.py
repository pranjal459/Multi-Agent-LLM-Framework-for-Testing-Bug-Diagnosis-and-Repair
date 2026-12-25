def is_leap_year(year):
    """Return True for leap years: divisible by 4, except centuries, unless divisible by 400.

    >>> is_leap_year(2024)
    True
    >>> is_leap_year(2023)
    False
    """
    return year % 4 == 0 and (year % 100 != 0 or year % 400 == 0)
