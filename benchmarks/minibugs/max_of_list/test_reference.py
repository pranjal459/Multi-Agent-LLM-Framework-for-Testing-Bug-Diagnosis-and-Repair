import pytest
from max_of_list import max_of_list


def test_ref_1():
    assert max_of_list([3, 9, 2]) == 9


def test_ref_2():
    assert max_of_list([1]) == 1


def test_ref_3():
    assert max_of_list([-5, -2, -9]) == -2


def test_ref_4():
    assert max_of_list([-1]) == -1

