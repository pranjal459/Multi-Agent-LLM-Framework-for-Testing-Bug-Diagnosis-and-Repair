def longest_word(sentence):
    """Return the longest word in the sentence (the first one if several are equally long),
    or an empty string if there are no words.

    >>> longest_word("I love programming")
    'programming'
    """
    best = ""
    for w in sentence.split():
        if len(w) >= len(best):
            best = w
    return best
