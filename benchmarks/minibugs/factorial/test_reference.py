import pytest
from factorial import factorial


def test_ref_1():
    assert factorial(5) == 120


def test_ref_2():
    assert factorial(0) == 1


def test_ref_3():
    assert factorial(1) == 1


def test_ref_4():
    assert factorial(3) == 6


def test_ref_5():
    assert factorial(10) == 3628800

