def capitalize_words(text):
    """Capitalise the first letter of every word and lower-case the rest.

    >>> capitalize_words("hello wORLD")
    'Hello World'
    """
    return " ".join(w.capitalize() for w in text.split(" "))
