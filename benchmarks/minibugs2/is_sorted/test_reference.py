import pytest
from is_sorted import is_sorted


def test_ref_1():
    assert is_sorted([1, 2, 3]) == True


def test_ref_2():
    assert is_sorted([3, 1, 2]) == False


def test_ref_3():
    assert is_sorted([1, 2, 2, 3]) == True


def test_ref_4():
    assert is_sorted([]) == True


def test_ref_5():
    assert is_sorted([5]) == True


def test_ref_6():
    assert is_sorted([2, 2]) == True


def test_ref_7():
    assert is_sorted([3, 2]) == False

