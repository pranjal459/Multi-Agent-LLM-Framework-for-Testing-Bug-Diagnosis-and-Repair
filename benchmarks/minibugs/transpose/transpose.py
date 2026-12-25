def transpose(matrix):
    """Return the transpose of a rectangular matrix (list of rows).

    >>> transpose([[1, 2], [3, 4]])
    [[1, 3], [2, 4]]
    """
    rows, cols = len(matrix), len(matrix[0])
    return [[matrix[r][c] for r in range(rows)] for c in range(rows)]
