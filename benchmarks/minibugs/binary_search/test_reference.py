import pytest
from binary_search import binary_search


def test_ref_1():
    assert binary_search([1, 3, 5, 7, 9], 7) == 3


def test_ref_2():
    assert binary_search([1, 3, 5, 7, 9], 4) == -1


def test_ref_3():
    assert binary_search([5], 5) == 0


def test_ref_4():
    assert binary_search([], 1) == -1


def test_ref_5():
    assert binary_search([1, 3], 3) == 1

