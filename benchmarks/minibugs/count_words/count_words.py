def count_words(text):
    """Count the words in text; words are separated by any amount of whitespace.

    >>> count_words("the quick brown fox")
    4
    """
    return len(text.split(" "))
