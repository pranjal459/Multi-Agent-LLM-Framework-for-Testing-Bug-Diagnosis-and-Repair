import pytest
from is_adult import is_adult


def test_ref_1():
    assert is_adult(18) == True


def test_ref_2():
    assert is_adult(30) == True


def test_ref_3():
    assert is_adult(17) == False


def test_ref_4():
    assert is_adult(0) == False

