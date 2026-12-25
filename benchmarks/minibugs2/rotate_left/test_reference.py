import pytest
from rotate_left import rotate_left


def test_ref_1():
    assert rotate_left([1, 2, 3, 4, 5], 2) == [3, 4, 5, 1, 2]


def test_ref_2():
    assert rotate_left([1, 2, 3, 4, 5], 7) == [3, 4, 5, 1, 2]


def test_ref_3():
    assert rotate_left([1, 2, 3], 0) == [1, 2, 3]


def test_ref_4():
    assert rotate_left([], 3) == []


def test_ref_5():
    assert rotate_left([1, 2, 3], 3) == [1, 2, 3]

