def is_palindrome(text):
    """Return True if text reads the same backwards, ignoring case, spaces and punctuation.

    >>> is_palindrome("racecar")
    True
    >>> is_palindrome("hello")
    False
    """
    cleaned = [ch.lower() for ch in text if ch.isalnum()]
    return cleaned == cleaned[::-1]
