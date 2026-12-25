def is_anagram(a, b):
    """Return True if a and b contain the same letters, ignoring case and spaces.

    >>> is_anagram("listen", "silent")
    True
    >>> is_anagram("abc", "abd")
    False
    """
    return sorted(a.replace(" ", "").lower()) == sorted(b.replace(" ", "").lower())
