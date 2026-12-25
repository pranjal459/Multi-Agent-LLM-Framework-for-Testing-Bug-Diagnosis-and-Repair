import pytest
from second_largest import second_largest


def test_ref_1():
    assert second_largest([3, 1, 2]) == 2


def test_ref_2():
    assert second_largest([4]) is None


def test_ref_3():
    assert second_largest([5, 5, 3]) == 3


def test_ref_4():
    assert second_largest([7, 7]) is None

