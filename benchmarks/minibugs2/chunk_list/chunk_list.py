def chunk_list(items, size):
    """Split a list into consecutive chunks of at most `size` items.

    >>> chunk_list([1, 2, 3, 4], 2)
    [[1, 2], [3, 4]]
    """
    return [items[i:i + size] for i in range(0, len(items) - 1, size)]
