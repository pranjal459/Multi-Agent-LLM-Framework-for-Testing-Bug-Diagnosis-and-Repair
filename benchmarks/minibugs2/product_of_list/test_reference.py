import pytest
from product_of_list import product_of_list


def test_ref_1():
    assert product_of_list([2, 3, 4]) == 24


def test_ref_2():
    assert product_of_list([5]) == 5


def test_ref_3():
    assert product_of_list([]) == 1


def test_ref_4():
    assert product_of_list([-2, 3]) == -6


def test_ref_5():
    assert product_of_list([0, 9]) == 0

