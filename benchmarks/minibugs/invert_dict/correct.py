def invert_dict(d):
    """Map each value to the list of keys that have it.

    >>> invert_dict({"a": 1, "b": 2})
    {1: ['a'], 2: ['b']}
    """
    inv = {}
    for k, v in d.items():
        inv.setdefault(v, []).append(k)
    return inv
