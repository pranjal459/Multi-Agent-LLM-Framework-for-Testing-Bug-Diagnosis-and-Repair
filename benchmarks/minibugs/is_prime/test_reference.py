import pytest
from is_prime import is_prime


def test_ref_1():
    assert is_prime(7) == True


def test_ref_2():
    assert is_prime(10) == False


def test_ref_3():
    assert is_prime(9) == False


def test_ref_4():
    assert is_prime(4) == False


def test_ref_5():
    assert is_prime(2) == True


def test_ref_6():
    assert is_prime(1) == False


def test_ref_7():
    assert is_prime(25) == False


def test_ref_8():
    assert is_prime(29) == True

