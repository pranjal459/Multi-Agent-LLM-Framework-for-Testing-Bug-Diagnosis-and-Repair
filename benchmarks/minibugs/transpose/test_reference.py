import pytest
from transpose import transpose


def test_ref_1():
    assert transpose([[1, 2], [3, 4]]) == [[1, 3], [2, 4]]


def test_ref_2():
    assert transpose([[1, 2, 3], [4, 5, 6]]) == [[1, 4], [2, 5], [3, 6]]


def test_ref_3():
    assert transpose([[1], [2], [3]]) == [[1, 2, 3]]

