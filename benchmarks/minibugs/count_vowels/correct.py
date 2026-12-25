def count_vowels(text):
    """Count the vowels (a, e, i, o, u) in text, ignoring case.

    >>> count_vowels("hello")
    2
    >>> count_vowels("rhythm")
    0
    """
    return sum(1 for ch in text if ch.lower() in "aeiou")
