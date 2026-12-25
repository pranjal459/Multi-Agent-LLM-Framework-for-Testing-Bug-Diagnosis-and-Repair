import pytest
from gcd import gcd


def test_ref_1():
    assert gcd(35, 21) == 7


def test_ref_2():
    assert gcd(17, 0) == 17


def test_ref_3():
    assert gcd(13, 13) == 13


def test_ref_4():
    assert gcd(37, 600) == 1


def test_ref_5():
    assert gcd(0, 5) == 5

